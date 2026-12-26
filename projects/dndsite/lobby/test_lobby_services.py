import pytest
from django.contrib.auth.models import User
from .models import Lobby, DefaultRoles, LobbyRole, LobbyMembershipUser
from characters.models import EntityBase, Character
from service.character_services import create_character_state
from service.role_services import get_gm_role, get_role_by_name, is_game_master
from service.lobby_services import (
    create_lobby_with_gm, add_user_as_player_to_lobby, 
    add_user_as_gm_to_lobby, set_user_role_in_lobby,
    create_lobby, add_user_to_lobby, get_lobby_by_id, get_users_in_lobby
)

@pytest.mark.django_db  
class TestLobbyModels:
    def test_create_lobby(self):
        lobby = create_lobby('Test Lobby')
        
        assert lobby.name == 'Test Lobby'
    
    def test_get_lobby_by_id(self):
        lobby = create_lobby('Existing Lobby')
        retrieved = get_lobby_by_id(lobby.id)
        
        assert retrieved is not None
        assert retrieved.id == lobby.id
    
    def test_get_nonexistent_lobby(self):
        result = get_lobby_by_id(99999)
        assert result is None
    
    @pytest.mark.parametrize('role_name', [DefaultRoles.GAME_MASTER.value, DefaultRoles.PLAYER.value])
    def test_create_role(self, role_name):
        role = LobbyRole.objects.create(name=role_name)
        
        assert role.name == role_name
        
@pytest.mark.django_db  
class TestLobbyMembership:
    def test_add_user_to_lobby(self):
        user = User.objects.create_user(username='testuser', password='password')
        lobby = create_lobby('Test Lobby')
        
        membership = add_user_to_lobby(user, lobby)
        
        assert membership.user == user
        assert membership.lobby == lobby
        
    def test_set_user_role_in_lobby(self):
        user = User.objects.create_user(username='testuser', password='password')
        lobby = create_lobby('Test Lobby')
        role = LobbyRole.objects.create(name='Custom Role')
        
        membership = add_user_to_lobby(user, lobby)
        set_user_role_in_lobby(user, lobby, role)
        
        refreshed = LobbyMembershipUser.objects.get(user=user, lobby=lobby)
        assert refreshed.role.name == 'Custom Role'

@pytest.mark.django_db  
class TestRoleServices:
    def test_get_gm_role(self):
        gm_role = get_gm_role()
        
        assert gm_role is not None
        assert gm_role.name == DefaultRoles.GAME_MASTER.value
    
    def test_get_role_by_name(self):
        role = LobbyRole.objects.create(name='Test Role')
        retrieved = get_role_by_name(role.name)
        
        assert retrieved is not None
        assert retrieved.id == role.id
        
    def test_get_nonexistent_role(self):
        result = get_role_by_name('NonExistentRole')
        assert result is None

@pytest.mark.django_db  
class TestLobbyServices:
    def test_create_lobby_with_gm(self):
        user = User.objects.create_user(username='gmuser', password='password', first_name='GM', last_name='User')
        lobby = create_lobby_with_gm(gm_user=user, new_lobby_name='GM Lobby')
        
        assert lobby.name == 'GM Lobby'
        membership = LobbyMembershipUser.objects.get(user=user, lobby=lobby)
        assert membership.role.name == DefaultRoles.GAME_MASTER.value
        
    def test_add_user_as_player_to_lobby(self):
        user = User.objects.create_user(username='player', password='password')
        lobby = create_lobby('Player Lobby')
        
        add_user_as_player_to_lobby(user=user, lobby=lobby)
        
        membership = LobbyMembershipUser.objects.get(user=user, lobby=lobby)
        assert membership.role.name == DefaultRoles.PLAYER.value
        
    def test_add_character_state(self):
        user = User.objects.create_user(username='testuser', password='password')
        entity_base_id = EntityBase.objects.create(entity_base_name='Human Warrior').id
        
        character = Character.objects.create(
            user=user,
            character_name='TestCharacter',
            entity_base_id=entity_base_id,
            max_hit_points=20,
            armor_class=15
        )
        
        lobby = create_lobby('Test Lobby')
        character_state = create_character_state(character, lobby)
        
        assert character_state.character == character
        assert character_state.lobby == lobby
        
@pytest.mark.django_db  
class TestLobbyUserManagement:
    def test_get_users_in_lobby(self):
        user1 = User.objects.create_user(username='user1', password='password')
        user2 = User.objects.create_user(username='user2', password='password')
        lobby = create_lobby('Test Lobby')
        
        add_user_to_lobby(user1, lobby)
        add_user_to_lobby(user2, lobby)
        
        users_in_lobby = get_users_in_lobby(lobby)
        
        assert len(users_in_lobby) == 2
        
    def test_get_characters_in_lobby(self):
        user = User.objects.create_user(username='testuser', password='password')
        entity_base = EntityBase.objects.create(entity_base_name='Human Warrior')
        lobby = create_lobby('Test Lobby')
        
        Character.objects.create(
            user=user, character_name='Char1', entity_base=entity_base
        )
        Character.objects.create(
            user=user, character_name='Char2', entity_base=entity_base
        )
        
        # Note: Characters need to be in lobby via states/positions for this query
        
@pytest.mark.django_db  
class TestLobbyRoleManagement:
    def test_user_has_role_gm(self):
        user = User.objects.create_user(username='gmuser', password='password')
        lobby = create_lobby('Test Lobby')
        
        # First add GM role
        membership = add_user_to_lobby(user, lobby)
        gm_role = get_gm_role()
        set_user_role_in_lobby(user, lobby, gm_role)
        
        result = is_game_master(user, lobby.id)
        assert result == True
        
    def test_user_not_member(self):
        user = User.objects.create_user(username='user', password='password')
        lobby = create_lobby('Test Lobby')
        
        # User is not a member of this lobby
        result = is_game_master(user, lobby.id)
        assert result == False

