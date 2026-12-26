import pytest
from django.contrib.auth.models import User
from lobby.models import Lobby
from ..models import EntityBase, CharacterStats, CharacterMoney, \
    CharacterSpellCircleSlots, Character, CharacterState, CharacterPosition, HealActionType
from service.character_services import (
    create_entity_base, get_entity_base_by_id, get_all_entity_bases,
    create_character, create_npc, create_character_for_npc,
    create_character_state, get_or_create_character_state_for_lobby,
    create_character_position, set_character_position, 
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
    
    def test_get_entity_base_by_id(self):
        entity = EntityBase.objects.create(entity_base_name='Test Base')
        retrieved = get_entity_base_by_id(entity.id)
        
        assert retrieved is not None
        assert retrieved.entity_base_name == 'Test Base'
    
    def test_get_nonexistent_entity(self):
        try:
            result = get_entity_base_by_id(99999)
            assert False, "Should have raised DoesNotExist"
        except EntityBase.DoesNotExist:
            pass  # Expected behavior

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
    def test_create_character_state(self):
        user = User.objects.create_user(username='testuser', password='password')
        entity_base = EntityBase.objects.create(entity_base_name='Human Warrior')
        lobby_id = None  # Would need real lobby
        
@pytest.mark.django_db  
class TestCharacterPositionServices:
    def test_create_character_position(self):
        user = User.objects.create_user(username='testuser', password='password')
        entity_base = EntityBase.objects.create(entity_base_name='Human Warrior')
        
        character = Character.objects.create(
            user=user, character_name='TestChar', entity_base=entity_base
        )
        lobby_id = None  # Would need real lobby
        
@pytest.mark.django_db  
class TestCharacterMovement:
    def test_move_character(self):
        user = User.objects.create_user(username='testuser', password='password')
        entity_base = EntityBase.objects.create(entity_base_name='Human Warrior')
        
        character = Character.objects.create(
            user=user, character_name='Mover', entity_base=entity_base
        )
        location_id = None  # Would need real location
        
    def test_move_to_occupied_position(self):
        user = User.objects.create_user(username='testuser', password='password')
        entity_base = EntityBase.objects.create(entity_base_name='Human Warrior')
        
        character1 = Character.objects.create(
            user=user, character_name='Char1', entity_base=entity_base
        )
        character2 = Character.objects.create(
            user=user, character_name='Char2', entity_base=entity_base
        )
        
        # Both characters start at same position
        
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

@pytest.mark.django_db  
class TestPositionManagement:
    def test_is_position_occupied(self):
        user = User.objects.create_user(username='testuser', password='password')
        entity_base = EntityBase.objects.create(entity_base_name='Human Warrior')
        
        character = Character.objects.create(
            user=user, character_name='Occupier', entity_base=entity_base
        )
        
        # Create a position (would need real location)

