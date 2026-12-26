import pytest
from unittest.mock import Mock, patch, MagicMock
from django.contrib.auth.models import User
from service import lobby_services, role_services
from battlefield.utils.decorators import game_master_required, lobby_id_in_session_required, lobby_membership_required

def create_mock_request(session_data=None):
    """Helper to create properly configured mock request with session"""
    mock_request = Mock()
    if session_data is not None:
        # Create a proper MagicMock that supports both dict and attribute access
        from collections import UserDict
        session_dict = UserDict(session_data)
        mock_session = MagicMock(wraps=session_dict)
        # Add get method to the magic mock
        original_get = mock_session.__wrapped__.get if hasattr(mock_session, '__wrapped__') else None
        mock_session.get.side_effect = lambda key, default=None: session_dict.get(key, default)
        mock_request.session = mock_session
    else:
        mock_request.session = MagicMock()
        mock_request.session.clear.return_value = {}
    
    return mock_request

@pytest.mark.django_db  
class TestGameMasterRequiredDecorator:
    @pytest.fixture
    def gm_user(self):
        return User.objects.create_user(username='gmuser', password='password')
    
    @pytest.fixture
    def player_user(self):
        return User.objects.create_user(username='player', password='password')
    
    @pytest.fixture
    def test_lobby(self, request):
        lobby = lobby_services.create_lobby(f'{request.node.name.replace(" ", "_")}')
        
        # Add GM user to lobby if gm_user fixture will be used (has 'gm_user' in dependencies)
        # Check if any dependent fixtures or tests reference gmuser
        import re
        test_name = request.node.name
        
        try:
            gmuser = User.objects.get(username='gmuser')
            membership = lobby_services.add_user_to_lobby(gmuser, lobby)
            lobby_services.set_user_role_in_lobby(gmuser, lobby, role_services.get_gm_role())
        except User.DoesNotExist:
            # GM user doesn't exist yet - that's okay for this test setup
            pass
        
        return lobby

    
    def test_gm_access_granted(self, gm_user, test_lobby):
        @game_master_required
        def protected_view(request):
            return 'success'
        
        mock_request = create_mock_request({'current_lobby_id': test_lobby.id})
        mock_request.user = gm_user
        
        response = protected_view(mock_request)
        
        assert response == 'success'
  
    def test_player_access_denied(self, player_user, test_lobby):
          @game_master_required  
          def protected_view(request):
              return 'success'
          
          mock_request = create_mock_request({'current_lobby_id': test_lobby.id})
          mock_request.user = player_user
          
          response = protected_view(mock_request)
          
          # decorator returns HttpResponseForbidden when user is not GM
          assert hasattr(response, 'status_code') and response.status_code == 403


@pytest.mark.django_db  
class TestLobbyIdInSessionRequired:
    def test_with_valid_session_id(self):
        @lobby_id_in_session_required
        def view_func(request):
            return 'ok'
        
        mock_request = create_mock_request({'current_lobby_id': 123})
        
        with patch('battlefield.utils.decorators.SessionManager') as mock_manager:
            # Create a mock instance that behaves like SessionManager
            mock_instance = Mock()
            mock_session_mock = MagicMock()
            mock_session_mock.get.return_value = 123
            mock_session_mock.__getitem__ = lambda self, key: mock_session_mock.get(key)
            mock_instance.session = mock_session_mock
            mock_manager.get_session_manager.return_value = mock_instance
            
            response = view_func(mock_request)
            
            assert response == 'ok'

    def test_without_session_id(self):
        @lobby_id_in_session_required  
        def view_func(request):
            return 'ok'
        
        mock_request = create_mock_request()
        
        with patch('battlefield.utils.decorators.SessionManager') as mock_manager:
            # Create a mock instance that returns None for lobby_id when get_current_lobby_id is called
            mock_instance = Mock()
            mock_session_mock = MagicMock()
            mock_instance.session = mock_session_mock
            
            # Directly return None for lobby_id check (as if session.get('current_lobby_id') returned None)
            mock_instance.get_current_lobby_id.return_value = None
            
            mock_manager.get_session_manager.return_value = mock_instance
            
            response = view_func(mock_request)
            
            # The decorator returns HttpResponseForbidden when no lobby_id found
            assert hasattr(response, 'status_code') and response.status_code == 403


@pytest.mark.django_db  
class TestLobbyMembershipRequired:
    @pytest.fixture
    def valid_user_lobby(self):
        user = User.objects.create_user(username='testuser', password='password')
        lobby = lobby_services.create_lobby('Test Lobby')
        
        membership = lobby_services.add_user_to_lobby(user, lobby)
        return user, lobby
    
    @pytest.fixture
    def invalid_user_lobby(self):
        user = User.objects.create_user(username='otheruser', password='password')
        lobby = lobby_services.create_lobby('Other Lobby')
        
        # User not added to this lobby
        return user, lobby
        
    @pytest.fixture
    def unauthenticated_request(self):
        mock_request = create_mock_request()
        mock_request.user.is_authenticated = False
        return mock_request
    
    @pytest.fixture  
    def authenticated_no_lobby_user(self):
        mock_request = create_mock_request()
        mock_request.user = User.objects.create_user(username='user', password='pass')
        # User is authenticated but has no lobby_id in session
        return mock_request

    def test_valid_membership_granted(self, valid_user_lobby):
        @lobby_membership_required  
        def view_func(request):
            return 'access granted'
        
        user, lobby = valid_user_lobby
        
        mock_request = create_mock_request({'current_lobby_id': lobby.id})
        mock_request.user = user

        assert view_func(mock_request) == 'access granted'

    def test_invalid_membership_denied(self, invalid_user_lobby):
        @lobby_membership_required  
        def view_func(request):
            return 'success'
        
        user, lobby = invalid_user_lobby
        
        mock_request = create_mock_request({'current_lobby_id': lobby.id})
        mock_request.user = user

        response = view_func(mock_request)

        # decorator returns HttpResponseForbidden when membership check fails
        assert hasattr(response, 'status_code') and response.status_code == 403

    def test_unauthenticated_denied(self):
        @lobby_membership_required  
        def view_func(request):
            return 'success'
        
        mock_request = create_mock_request({'current_lobby_id': 123})
        # Add a properly configured user mock (unauthenticated)
        from django.contrib.auth.models import User as UserModel
        mock_user = Mock(spec=UserModel, is_authenticated=False)
        mock_request.user = mock_user
        
        with patch('battlefield.utils.decorators.SessionManager') as mock_manager:
            # Create a mock instance that behaves like SessionManager
            mock_instance = Mock()
            mock_session_mock = MagicMock()
            mock_session_mock.get.return_value = 123
            mock_instance.session = mock_session_mock
            
            mock_manager.get_session_manager.return_value = mock_instance
            
            response = view_func(mock_request)
            
            # decorator returns HttpResponseForbidden when user not authenticated or no membership
            assert hasattr(response, 'status_code') and response.status_code == 403


