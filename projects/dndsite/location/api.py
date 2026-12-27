from ninja import Router
from ninja.errors import HttpError

from characters.schemas import CharacterPositionSchema
from location.schemas import AddCharacterSchema, CreateLocationSchema, LocationSchema
from service import location_services
from service.battle_events import broadcast_lobby, broadcast_location
from service.character_services import get_character_by_id
from service.errors import GameRuleError
from service.lobby_services import get_lobby_by_id
from service.placement_services import place_character
from service.role_services import is_game_master

router = Router()


def _get_lobby_for_gm(user, lobby_id: int):
    lobby = get_lobby_by_id(lobby_id)
    if lobby is None or not is_game_master(user, lobby.id):
        raise HttpError(403, "Has no GM role")
    return lobby


@router.get("{int:location_id}", response=LocationSchema)
def get_location(request, location_id: int):
    location = location_services.get_location_by_id(location_id)
    # A missing location gets the same answer as a foreign one, so ids cannot be probed
    if location is None or not location_services.has_user_access_to_location(request.user, location):
        raise HttpError(403, "You are not a member of this lobby")
    return location


@router.post("create", response=LocationSchema)
def create_location(request, data: CreateLocationSchema):
    lobby = _get_lobby_for_gm(request.user, data.lobbyId)
    try:
        location = location_services.create_location(
            lobby=lobby,
            name=data.locationName,
            description=data.locationDescription,
            rows_count=data.locationRowsCount,
            columns_count=data.locationColumnsCount,
        )
    except GameRuleError as error:
        raise HttpError(400, str(error))

    broadcast_lobby(lobby.id)
    return location


@router.post("add_character", response=CharacterPositionSchema)
def add_character(request, data: AddCharacterSchema):
    lobby = _get_lobby_for_gm(request.user, data.lobbyId)
    character = get_character_by_id(data.characterId)
    location = location_services.get_location_by_id(data.locationId)
    if character is None or location is None:
        raise HttpError(404, "Character or location not found")

    try:
        position = place_character(
            character=character, lobby=lobby, location=location, row=data.targetRow, column=data.targetColumn
        )
    except GameRuleError as error:
        raise HttpError(400, str(error))

    broadcast_location(position.location_id)
    return position
