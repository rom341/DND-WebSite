from django.http import Http404
from django.urls import reverse

LOCAL_HOSTS = ('127.0.0.1', 'localhost')
LOCAL_ADDRESSES = ('127.0.0.1', '::1')


def is_local_request(request) -> bool:
    """True only for a browser on the server computer.

    The tunnel program runs on the same computer, so its requests also come from 127.0.0.1. They differ by the
    public host name and by the headers that Cloudflare and other proxies add.
    """
    host = request.get_host().rsplit(':', 1)[0]
    is_proxied = any(name.startswith(('HTTP_CF_', 'HTTP_X_FORWARDED_')) for name in request.META)
    return host in LOCAL_HOSTS and request.META.get('REMOTE_ADDR') in LOCAL_ADDRESSES and not is_proxied


class LocalAdminMiddleware:
    """The admin panel does not exist for requests from outside. Must stand before CommonMiddleware."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.admin_url = reverse('admin:index')

    def __call__(self, request):
        request.is_admin_available = is_local_request(request)
        is_admin_page = f"{request.path_info.rstrip('/')}/".startswith(self.admin_url)
        if is_admin_page and not request.is_admin_available:
            raise Http404
        return self.get_response(request)
