"""Rules for placing characters on a map and moving them. Every entry point (page, API, WebSocket) uses these."""
import itertools

from django.contrib.auth.models import User
from django.db import transaction

from battlefield.utils.ruler import ruler
from characters.models import Character, CharacterPosition, EntityBase
from lobby.models import Lobby
from location.models import Location
from service import character_services
from service.errors import GameRuleError
from service.location_services import is_inside_map
from service.role_services import is_game_master, is_lobby_member

FEET_PER_CELL = 5
# SQLite cannot store larger integers
MAX_DB_ID = 2**63 - 1


def place_character(character: Character, lobby: Lobby, location: Location, row: int, column: int) -> CharacterPosition:
    if location.lobby_id != lobby.id:
        raise GameRuleError("The location belongs to another lobby")
    if not is_lobby_member(character.user, lobby.id):
        raise GameRuleError("The owner of the character is not a member of this lobby")
    if not is_inside_map(location, row, column):
        raise GameRuleError("Position is outside the map")

    with transaction.atomic():
        character_state = character_services.get_or_create_character_state_for_lobby(character, lobby)
        if CharacterPosition.objects.filter(character_state=character_state, location=location).exists():
            raise GameRuleError("The character is already in this location")
        if character_services.is_position_occupied(location, row, column):
            raise GameRuleError("Position occupied")
        return character_services.create_character_position(
            character_state=character_state, location=location, row=row, column=column
        )


def place_npcs(user: User, lobby: Lobby, location: Location, count: int, entity_base: EntityBase | None = None,
               new_name: str = "", **numbers) -> list[CharacterPosition]:
    """Put new NPCs on the first free cells of the map, all or nothing.

    Without a template a new one is made from new_name; numbers are hit points, armor class and speed.
    """
    with transaction.atomic():
        occupied = set(CharacterPosition.objects.filter(location=location).values_list('row', 'column'))
        cells = itertools.product(range(location.rows_count), range(location.columns_count))
        free_cells = list(itertools.islice((cell for cell in cells if cell not in occupied), count))
        if len(free_cells) < count:
            raise GameRuleError("Not enough free cells on the map")

        taken_names = set(Character.objects.filter(states__lobby=lobby).values_list('character_name', flat=True))
        if entity_base is None:
            entity_base = character_services.create_entity_base(new_name)
        npcs = character_services.create_npc(user, entity_base, count, taken_names, **numbers)
        return [
            place_character(npc, lobby, location, row, column) for npc, (row, column) in zip(npcs, free_cells)
        ]


def remove_character(character: Character, location: Location) -> None:
    """Take a character off the map. An NPC that is on no other map is deleted, a player's character is kept."""
    with transaction.atomic():
        CharacterPosition.objects.filter(character_state__character=character, location=location).delete()
        if character.is_npc and not CharacterPosition.objects.filter(character_state__character=character).exists():
            character.delete()


def can_move_character(user: User, character: Character, lobby_id: int) -> bool:
    """The owner moves their own character, the GM moves any character of the lobby."""
    return character.user_id == user.id or is_game_master(user, lobby_id)


def move_character_by_user(user: User, lobby_id: int, location_id: int, character_id: int, row: int, column: int) -> Location:
    """Move a character on behalf of a lobby member; return the location that changed."""
    if max(abs(location_id), abs(character_id)) > MAX_DB_ID:
        raise GameRuleError("Invalid request")

    with transaction.atomic():
        position = CharacterPosition.objects.select_related('location', 'character_state__character').filter(
            location_id=location_id, location__lobby_id=lobby_id, character_state__character_id=character_id
        ).first()
        if position is None:
            raise GameRuleError("Character not found in this location")

        location = position.location
        character = position.character_state.character
        if not can_move_character(user, character, lobby_id):
            raise GameRuleError("You cannot move this character")
        if not is_inside_map(location, row, column):
            raise GameRuleError("Position is outside the map")
        if ruler(position.column, position.row, column, row) > character.movement_speed / FEET_PER_CELL:
            raise GameRuleError("Not enough movement speed")
        if character_services.is_position_occupied(location, row, column):
            raise GameRuleError("Position occupied")

        character_services.move_character(character, location, row, column)
        return location
