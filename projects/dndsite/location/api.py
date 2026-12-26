from ninja import NinjaAPI
from ninja.errors import HttpError
from ninja.security import django_auth
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404

from characters.models import Character
from characters.schemas import CharacterPositionSchema
from location.models import Location
from lobby.models import Lobby
from location.schemas import AddCharacterToLocationSchema
from service.battle_events import broadcast_location
from service.errors import GameRuleError
from service.placement_services import place_character
from service.role_services import is_game_master

app = NinjaAPI(auth=django_auth, docs_decorator=staff_member_required)

@app.post("location/add_character_to_location", response=CharacterPositionSchema)
def add_character(request, addCharacterToLocationSchema: AddCharacterToLocationSchema):
    data = addCharacterToLocationSchema
    lobby = get_object_or_404(Lobby, id=data.lobbyId)
    if not is_game_master(request.user, lobby.id):
        raise HttpError(403, "Has no GM role")

    try:
        position = place_character(
            character=get_object_or_404(Character, id=data.characterId),
            lobby=lobby,
            location=get_object_or_404(Location, id=data.locationId),
            row=data.targetRow,
            column=data.targetColumn
        )
    except GameRuleError as error:
        raise HttpError(400, str(error))

    broadcast_location(position.location_id)
    return position
