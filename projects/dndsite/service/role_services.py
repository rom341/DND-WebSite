from typing import Optional

from django.contrib.auth.models import User

from lobby.models import DefaultRoles, LobbyMembershipUser, LobbyRole


def get_gm_role() -> LobbyRole:
    return _get_or_create_default_role(DefaultRoles.GAME_MASTER)


def get_player_role() -> LobbyRole:
    return _get_or_create_default_role(DefaultRoles.PLAYER)


def _get_or_create_default_role(default_role: DefaultRoles) -> LobbyRole:
    """No migration seeds the roles, so a default role is created on first use."""
    role, _ = LobbyRole.objects.get_or_create(name=default_role.value)
    return role


def get_role_by_name(role_name: str) -> Optional[LobbyRole]:
    return LobbyRole.objects.filter(name=role_name).first()


def get_membership(user: User, lobby_id: int) -> Optional[LobbyMembershipUser]:
    if not user.is_authenticated:
        return None
    return LobbyMembershipUser.objects.select_related('role').filter(user=user, lobby_id=lobby_id).first()


def is_lobby_member(user: User, lobby_id: int) -> bool:
    return get_membership(user, lobby_id) is not None


def is_game_master(user: User, lobby_id: int) -> bool:
    membership = get_membership(user, lobby_id)
    return (
        membership is not None
        and membership.role is not None
        and membership.role.name == DefaultRoles.GAME_MASTER.value
    )
