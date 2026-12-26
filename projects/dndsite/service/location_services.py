from typing import Optional

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db.models import QuerySet

from lobby.models import Lobby
from location.models import Location
from service.errors import GameRuleError
from service.role_services import is_lobby_member


def create_location(name: str, lobby: Lobby, description: str = "", rows_count: int = 10, columns_count: int = 10) -> Location:
    location = Location(
        name=name, lobby=lobby, description=description, rows_count=rows_count, columns_count=columns_count
    )
    try:
        location.full_clean()
    except ValidationError as error:
        raise GameRuleError(" ".join(error.messages)) from None
    location.save()
    return location


def get_location_by_id(location_id: int) -> Optional[Location]:
    return Location.objects.filter(id=location_id).first()


def get_locations_for_lobby(lobby: Lobby) -> QuerySet[Location]:
    return get_locations_for_lobby_by_id(lobby.id)


def get_locations_for_lobby_by_id(lobby_id: int) -> QuerySet[Location]:
    return Location.objects.filter(lobby_id=lobby_id)


def has_user_access_to_location(user: User, location: Location) -> bool:
    return is_lobby_member(user, location.lobby_id)


def is_inside_map(location: Location, row: int, column: int) -> bool:
    return 0 <= row < location.rows_count and 0 <= column < location.columns_count
