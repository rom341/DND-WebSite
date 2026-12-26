from django.contrib.auth.backends import ModelBackend
from django.core.cache import cache
from django.core.exceptions import PermissionDenied

MAX_FAILED_LOGINS = 10
BLOCK_SECONDS = 5 * 60


def _get_key(request, username) -> str:
    """One address guessing one name. Behind the tunnel only Cloudflare knows the real address."""
    address = ''
    if request is not None:
        address = request.META.get('HTTP_CF_CONNECTING_IP') or request.META.get('REMOTE_ADDR', '')
    # repr() keeps the key valid for any characters, the hash keeps it short
    return f"failed-logins-{hash(repr((address, str(username).lower())))}"


def is_login_blocked(request, username) -> bool:
    return cache.get(_get_key(request, username), 0) >= MAX_FAILED_LOGINS


class LimitedModelBackend(ModelBackend):
    """Password login with a limit on failed attempts, for the site and for the admin panel."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            return None
        if is_login_blocked(request, username):
            raise PermissionDenied("Too many failed logins")

        user = super().authenticate(request, username=username, password=password, **kwargs)
        key = _get_key(request, username)
        if user is not None:
            cache.delete(key)
        elif not cache.add(key, 1, BLOCK_SECONDS):
            cache.incr(key)
        return user
