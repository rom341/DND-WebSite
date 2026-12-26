import pytest
from django.contrib.auth.models import User
from lobby.forms.add_user_to_lobby_form import AddUserToLobbyForm

@pytest.mark.django_db  
class TestAddUserToLobbyForm:
    @pytest.fixture
    def test_lobby(self):
        return Lobby.objects.create_lobby('Test Lobby')
    
    @pytest.fixture  
    def valid_user_id(self, test_lobby):
        user = User.objects.create_user(username='newuser', password='password')
        
@pytest.mark.django_db  
class TestAddUserToLobbyFormWithExistingUsers:
    @pytest.fixture  
    def lobby_with_users(self):
        from lobby.models import LobbyMembershipUser

