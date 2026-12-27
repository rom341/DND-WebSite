import pytest
from unittest.mock import Mock, MagicMock, patch
import core.managers as managers

def get_session_manager():
    """Get SessionManager class"""
    try:
        from .SessionManager import SessionManager as SM
        return SM
    except ImportError:
        raise

@pytest.fixture
def mock_session():
    session = {'current_lobby_id': 123, 'current_location_id': 456}
    return Mock(session=session)

class TestSessionManager:
    
    @pytest.fixture  
    def empty_session(self):
        session_mock = MagicMock()
        session_mock.get.return_value = None
        return Mock(session=session_mock)

    def test_get_current_lobby_id(self, mock_session):
        SessionManager = get_session_manager()
        manager = SessionManager(mock_session.session)
        
        lobby_id = manager.get_current_lobby_id()
        
        assert lobby_id == 123
    
    def test_set_current_lobby_id(self, mock_session):
        SessionManager = get_session_manager()
        manager = SessionManager(mock_session.session)
        
        new_id = 999
        
        manager.set_current_lobby_id(new_id)
        
        assert mock_session.session['current_lobby_id'] == new_id
    
    def test_get_current_location_id(self, mock_session):
        SessionManager = get_session_manager()
        manager = SessionManager(mock_session.session)

        
        location_id = manager.get_current_location_id()
        
        assert location_id == 456
    
    def test_set_current_location_id(self, mock_session):
        SessionManager = get_session_manager()
        manager = SessionManager(mock_session.session)
        
        new_id = 789
        
        manager.set_current_location_id(new_id)
        
        assert mock_session.session['current_location_id'] == new_id
    
    def test_get_none_values_when_not_set(self, empty_session):
        SessionManager = get_session_manager()
        manager = SessionManager(empty_session.session)
        
        lobby_id = manager.get_current_lobby_id()
        location_id = manager.get_current_location_id()
        
        assert lobby_id is None
        assert location_id is None
    
    def test_create_manager_from_request(self, mock_session):
        manager = get_session_manager().get_session_manager(mock_session)
        assert manager.get_current_lobby_id() == 123

@pytest.mark.django_db
class TestSessionManagerWithModels:
    def test_get_current_lobby_and_location(self, default_test_locations_list):
        location = default_test_locations_list[1]
        manager = get_session_manager()({'current_lobby_id': location.lobby_id, 'current_location_id': location.id})
        assert manager.get_current_lobby() == location.lobby
        assert manager.get_current_location() == location

    def test_missing_objects_are_none(self):
        manager = get_session_manager()({'current_lobby_id': 1, 'current_location_id': 1})
        assert manager.get_current_lobby() is None
        assert manager.get_current_location() is None
