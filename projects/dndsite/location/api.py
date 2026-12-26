from ninja import NinjaAPI
from ninja.errors import HttpError
from ninja.security import django_auth
from django.contrib.admin.views.decorators import staff_member_required

from characters.schemas import CharacterPositionSchema
from location.schemas import AddCharacterToLocationSchema
from service.battle_events import broadcast_location
from service.character_services import get_character_by_id
from service.errors import GameRuleError
from service.lobby_services import get_lobby_by_id
from service.location_services import get_location_by_id
from service.placement_services import place_character
from service.role_services import is_game_master

app = NinjaAPI(auth=django_auth, docs_decorator=staff_member_required)

@app.post("location/add_character_to_location", response=CharacterPositionSchema)
def add_character(request, addCharacterToLocationSchema: AddCharacterToLocationSchema):
    data = addCharacterToLocationSchema
    lobby = get_lobby_by_id(data.lobbyId)
    if lobby is None or not is_game_master(request.user, lobby.id):
        raise HttpError(403, "Has no GM role")

    character = get_character_by_id(data.characterId)
    location = get_location_by_id(data.locationId)
    if character is None or location is None:
        raise HttpError(404, "Character or location not found")

    try:
        position = place_character(
            character=character,
            lobby=lobby,
            location=location,
            row=data.targetRow,
            column=data.targetColumn
        )
    except GameRuleError as error:
        raise HttpError(400, str(error))

    broadcast_location(position.location_id)
    return position
