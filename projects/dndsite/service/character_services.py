import itertools

from django.db import transaction

from characters.models import (
    Character, CharacterMoney, CharacterPosition, CharacterSkills, CharacterSpellCircleSlots, CharacterSpells,
    CharacterState, CharacterStats, EntityBase, HealActionType,
)
from characters.utils.importers.longstory_character_importer import parse_longstory_character
from lobby.models import Lobby
from location.models import Location
from service.role_services import is_game_master, is_lobby_member

MIN_HIT_POINTS = -10000
NPC_MOVEMENT_SPEED = 30

def create_entity_base(entity_base_name: str, character_class: str = None, race: str = None, 
    alignment: str = None, size: str = None, age: int = None, height: str = None, 
    weight: str = None, mastery: int = 0) -> EntityBase:
    return EntityBase.objects.create(
        entity_base_name=entity_base_name, character_class=character_class, race=race,
        alignment=alignment, size=size, age=age, height=height, weight=weight, mastery=mastery
    )

def get_entity_base_by_id(id: int) -> EntityBase:
    return EntityBase.objects.get(id=id)

def get_all_entity_bases() -> list[EntityBase]:
    return EntityBase.objects.all()

def create_npc(user, entity_base: EntityBase, count: int = 1, taken_names=()) -> list[Character]:
    """Numbered names, so that the GM can tell several identical NPCs apart."""
    numbers = (number for number in itertools.count(1) if _get_npc_name(entity_base, number) not in taken_names)
    return [
        create_character_for_npc(user, entity_base, _get_npc_name(entity_base, number))
        for number in itertools.islice(numbers, count)
    ]

def _get_npc_name(entity_base: EntityBase, number: int) -> str:
    suffix = f" {number}"
    max_length = Character._meta.get_field('character_name').max_length
    return f"npc_{entity_base.entity_base_name}"[:max_length - len(suffix)] + suffix

def get_character_by_id(character_id: int) -> Character:
    return Character.objects.get(id=character_id)

def get_user_characters(user):
    return Character.objects.filter(user=user).select_related('entity_base')

def create_character(user, character_name: str, entity_base_id: int, level: int = 1, 
    experience: int = 0, max_hit_points: int = 0, is_npc: bool = False,
    money=None, stats=None, spell_circle_slots=None):
    return Character.objects.create(
        user=user, character_name=character_name, entity_base_id=entity_base_id,
        level=level, experience=experience, max_hit_points=max_hit_points,
        is_npc=is_npc, money=money, stats=stats, spell_circle_slots=spell_circle_slots
    )

def create_character_for_npc(user, entity_base: EntityBase, name: str | None = None):
    # EntityBase has no hit points: the GM sets them for each NPC in the admin
    return Character.objects.create(
        user=user, character_name=name or f"npc_{entity_base.entity_base_name}"[:100],
        entity_base_id=entity_base.id, max_hit_points=0, movement_speed=NPC_MOVEMENT_SPEED, is_npc=True
    )

def resolve_entity_base(selected_id: int | None, fields: dict) -> EntityBase:
    """Reuse the selected template while its fields are unchanged, otherwise save a new one."""
    selected = EntityBase.objects.filter(id=selected_id).first() if selected_id else None

    def normalized(value):
        return '' if value is None else str(value).strip()

    if selected and all(normalized(getattr(selected, name)) == normalized(value) for name, value in fields.items()):
        return selected
    return EntityBase.objects.create(**fields)

def create_player_character(user, entity_base_fields: dict, character_fields: dict, stats: dict, money: dict,
    selected_entity_base_id: int | None = None, spell_circle_slots: dict | None = None) -> Character:
    """Create a character with everything that belongs to it, all or nothing."""
    with transaction.atomic():
        entity_base = resolve_entity_base(selected_entity_base_id, entity_base_fields)
        return Character.objects.create(
            user=user,
            character_name=entity_base.entity_base_name,
            entity_base=entity_base,
            stats=CharacterStats.objects.create(**stats),
            money=CharacterMoney.objects.create(**money),
            spell_circle_slots=CharacterSpellCircleSlots.objects.create(**spell_circle_slots) if spell_circle_slots else None,
            **character_fields
        )

def import_longstory_character(user, file_content: str) -> Character:
    """Raise GameRuleError when the file is not a Long Story Short character."""
    return create_player_character(user, **parse_longstory_character(file_content))

def create_skill(fields: dict) -> CharacterSkills:
    return CharacterSkills.objects.create(**fields)

def create_spell(fields: dict) -> CharacterSpells:
    return CharacterSpells.objects.create(is_using_spell_circle=True, **fields)

def get_characters_in_location(location: Location):
    return Character.objects.filter(states__position__location=location)

def get_characters_available_for_user_in_location(user, location: Location):
    """The GM controls every character of the location, a player only their own."""
    if is_game_master(user, location.lobby_id):
        return get_characters_in_location(location)
    if is_lobby_member(user, location.lobby_id):
        return get_characters_in_location(location).filter(user=user)
    return Character.objects.none()

def change_health(character_state: CharacterState, heal_value: int, heal_type: int) -> CharacterState:
    """Heal up to the character's maximum or deal damage. Hit points are stored per lobby."""
    if not character_state:
        raise ValueError("Character state cannot be None")

    with transaction.atomic():
        # Read again under the lock: two players may heal and hit the same character at once
        character_state.refresh_from_db(fields=["current_hit_points"])
        current = character_state.current_hit_points
        # Forms send the action type as a string
        if int(heal_type) == HealActionType.Heal:
            healed = min(current + heal_value, character_state.character.max_hit_points)
            new_health = max(current, healed)
        else:
            new_health = max(MIN_HIT_POINTS, current - heal_value)

        character_state.current_hit_points = new_health
        character_state.save(update_fields=["current_hit_points"])
    return character_state

def create_character_state(character: Character, lobby: Lobby) -> CharacterState:
    return CharacterState.objects.create(
        character=character, lobby=lobby, current_hit_points=character.max_hit_points
    )

def get_or_create_character_state_for_lobby(character: Character, lobby: Lobby):
    try:
        return CharacterState.objects.get(character=character, lobby=lobby)
    except CharacterState.DoesNotExist:
        return create_character_state(character, lobby)

def create_character_position(character_state: CharacterState, location: Location, row: int, column: int):
    return CharacterPosition.objects.create(
        character_state=character_state, location=location, row=row, column=column
    )

def set_character_position(character_state: CharacterState, location: Location, row: int, column: int):
    character_position = CharacterPosition.objects.get(character_state=character_state, location=location)
    character_position.row = row
    character_position.column = column
    character_position.save()
    return character_position

def get_character_position_in_location(character: Character, location: Location):
    try:
        return CharacterPosition.objects.get(
            character_state__character=character, location=location
        )
    except CharacterPosition.DoesNotExist:
        return None

def get_all_character_positions_in_location(location: Location):
    return CharacterPosition.objects.filter(location=location).select_related('character_state__character__entity_base')

def get_all_character_positions_in_location_by_id(location_id: int):
    return CharacterPosition.objects.filter(location__id=location_id).select_related('character_state__character')

def move_character(character: Character, location: Location, new_row: int, new_column: int):
    current_position = get_character_position_in_location(character, location)
    
    if not current_position:
        return None
    
    if CharacterPosition.objects.filter(location=location, row=new_row, column=new_column).exists():
        return None
    
    character_position = CharacterPosition.objects.get(
        character_state__character=character, location=location
    )
    character_position.row = new_row
    character_position.column = new_column
    character_position.save()
    return character_position

def is_position_occupied(location: Location, row: int, column: int):
    return CharacterPosition.objects.filter(location=location, row=row, column=column).exists()
