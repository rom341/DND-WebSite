import pytest
from django.contrib.auth.models import User
from lobby.models import Lobby
from ..models import EntityBase, CharacterStats, CharacterMoney, \
    CharacterSpellCircleSlots, Character, CharacterState, CharacterPosition, HealActionType
from service.character_services import (
    create_entity_base, get_all_entity_bases,
    create_character, create_npc, create_character_for_npc,
    create_character_state, get_or_create_character_state_for_lobby,
    create_character_position,
    move_character, is_position_occupied, get_character_position_in_location,
    get_all_character_positions_in_location, change_health
)

@pytest.mark.django_db  
class TestEntityBaseServices:
    def test_create_entity_base(self):
        entity = create_entity_base(
            entity_base_name='Human Wizard',
            character_class='Wizard',
            race='Human',
            alignment='True Neutral'
        )
        
        assert entity.entity_base_name == 'Human Wizard'
        assert entity.character_class == 'Wizard'
    
@pytest.mark.django_db  
class TestCharacterServices:
    def test_create_character(self):
        user = User.objects.create_user(username='testuser', password='password')
        entity_base = EntityBase.objects.create(entity_base_name='Human Warrior')
        stats = CharacterStats.objects.create()
        money = CharacterMoney.objects.create()
        slots = CharacterSpellCircleSlots.objects.create()
        
        character = create_character(
            user=user,
            character_name='Hero',
            entity_base_id=entity_base.id,
            level=5,
            experience=1000,
            max_hit_points=40,
            is_npc=False
        )
        
        assert character.character_name == 'Hero'
        assert character.level == 5
        assert not character.is_npc
        
    def test_create_npc(self):
        user = User.objects.create_user(username='gmuser', password='password')
        entity_base = EntityBase.objects.create(
            entity_base_name='Goblin Scout', race='Goblin', alignment='Chaotic Evil'
        )
        
        npcs = create_npc(user=user, entity_base=entity_base, count=3)
        
        assert len(npcs) == 3
        for npc in npcs:
            assert npc.is_npc is True

    def test_create_character_for_npc(self):
        user = User.objects.create_user(username='gmuser', password='password')
        entity_base = EntityBase.objects.create(entity_base_name='Skeleton Warrior')
        
        npc = create_character_for_npc(user=user, entity_base=entity_base)
        
        assert npc.is_npc is True
        assert 'npc_' in npc.character_name

        
    def test_create_character_with_defaults(self):
        user = User.objects.create_user(username='testuser', password='password')
        entity_base = EntityBase.objects.create(entity_base_name='Human Warrior')
        
        character = create_character(user=user, character_name='Default Char', entity_base_id=entity_base.id)
        
        assert character.level == 1
        assert character.experience == 0
        
@pytest.mark.django_db  
class TestCharacterStateServices:
    def test_create_character_state(self, default_test_characters_list, default_test_lobbies_list):
        character = default_test_characters_list[0]
        character.max_hit_points = 17

        state = create_character_state(character, default_test_lobbies_list[0])

        assert state.current_hit_points == 17
        assert get_or_create_character_state_for_lobby(character, default_test_lobbies_list[0]) == state
        assert get_or_create_character_state_for_lobby(character, default_test_lobbies_list[1]) != state
        
@pytest.mark.django_db
class TestCharacterPositions:
    @pytest.fixture
    def location(self, default_test_locations_list):
        return default_test_locations_list[0]

    @pytest.fixture
    def positions(self, default_test_characters_list, location):
        return [
            create_character_position(create_character_state(character, location.lobby), location, row=0, column=column)
            for column, character in enumerate(default_test_characters_list[:2])
        ]

    def test_create_character_position(self, positions, location):
        assert list(get_all_character_positions_in_location(location)) == positions
        character = positions[1].character_state.character
        assert get_character_position_in_location(character, location) == positions[1]

    def test_move_character(self, positions, location):
        character = positions[0].character_state.character
        assert move_character(character, location, 3, 4)
        positions[0].refresh_from_db()
        assert (positions[0].row, positions[0].column) == (3, 4)

    def test_move_to_occupied_position(self, positions, location):
        character = positions[0].character_state.character
        assert move_character(character, location, 0, 1) is None
        positions[0].refresh_from_db()
        assert (positions[0].row, positions[0].column) == (0, 0)

    def test_is_position_occupied(self, positions, location, default_test_locations_list):
        assert is_position_occupied(location, 0, 1)
        assert not is_position_occupied(location, 1, 0)
        assert not is_position_occupied(default_test_locations_list[1], 0, 1)

@pytest.mark.django_db  
class TestHealthManagement:
    @pytest.fixture
    def state(self):
        user = User.objects.create_user(username='testuser', password='password')
        entity_base = EntityBase.objects.create(entity_base_name='Human Warrior')
        character = Character.objects.create(
            user=user, character_name='Warrior', entity_base=entity_base, max_hit_points=50
        )
        lobby = Lobby.objects.create(name='Test Lobby')
        return CharacterState.objects.create(character=character, lobby=lobby, current_hit_points=30)

    @pytest.mark.parametrize('heal_type,value,expected', [
        (HealActionType.Heal, 10, 40),
        (HealActionType.Heal, 30, 50),
        (HealActionType.Damage, 10, 20),
        (HealActionType.Damage, 20000, -10000),
    ])
    def test_change_health(self, state, heal_type, value, expected):
        change_health(state, heal_value=value, heal_type=heal_type)

        state.refresh_from_db()
        assert state.current_hit_points == expected
