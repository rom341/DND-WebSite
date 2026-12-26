from typing import Optional

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import QuerySet

from characters.models import Character
from lobby.models import Lobby, LobbyMembershipUser, LobbyRole
from service.role_services import get_gm_role, get_player_role


def create_lobby(new_lobby_name: str) -> Lobby:
    return Lobby.objects.create(name=new_lobby_name)


def create_lobby_with_gm(gm_user: User, new_lobby_name: str) -> Lobby:
    with transaction.atomic():
        new_lobby = create_lobby(new_lobby_name=new_lobby_name)
        add_user_as_gm_to_lobby(user=gm_user, lobby=new_lobby)
        return new_lobby


def get_lobby_by_id(lobby_id: int) -> Optional[Lobby]:
    return Lobby.objects.filter(id=lobby_id).first()


def get_lobbys_with_user(user: User) -> QuerySet[Lobby]:
    return Lobby.objects.filter(user_memberships__user=user)


def get_users_in_lobby(lobby: Lobby) -> QuerySet[User]:
    return User.objects.filter(lobby_memberships__lobby=lobby)


def get_users_outside_lobby(lobby: Lobby) -> QuerySet[User]:
    return User.objects.exclude(id__in=get_users_in_lobby(lobby).values('id'))


def get_characters_in_lobby(lobby: Lobby) -> QuerySet[Character]:
    return Character.objects.filter(states__position__location__lobby=lobby)


def get_characters_available_to_add(lobby: Lobby) -> QuerySet[Character]:
    """Characters of the lobby members that are not on any map of the lobby yet."""
    return Character.objects.filter(
        user__in=get_users_in_lobby(lobby)
    ).exclude(id__in=get_characters_in_lobby(lobby).values('id'))


def add_user_to_lobby(user: User, lobby: Lobby, role: Optional[LobbyRole] = None) -> LobbyMembershipUser:
    return LobbyMembershipUser.objects.create(user=user, lobby=lobby, role=role)


def add_user_as_player_to_lobby(user: User, lobby: Lobby) -> LobbyMembershipUser:
    return add_user_to_lobby(user=user, lobby=lobby, role=get_player_role())


def add_user_as_gm_to_lobby(user: User, lobby: Lobby) -> LobbyMembershipUser:
    return add_user_to_lobby(user=user, lobby=lobby, role=get_gm_role())


def set_user_role_in_lobby(user: User, lobby: Lobby, role: LobbyRole) -> LobbyMembershipUser:
    membership = LobbyMembershipUser.objects.get(user=user, lobby=lobby)
    membership.role = role
    membership.save()
    return membership
