from django.http import HttpRequest

from service.lobby_services import get_lobby_by_id
from service.location_services import get_location_by_id


class SessionManager:
    _current_lobby_id = 'current_lobby_id'
    _current_location_id = 'current_location_id'

    def __init__(self, session: dict):
        self.session = session

    def get_current_lobby_id(self):
        return self.session.get(self._current_lobby_id)
    
    def set_current_lobby_id(self, lobby_id):
        self.session[self._current_lobby_id] = lobby_id
    
    def get_current_lobby(self):
        return get_lobby_by_id(lobby_id=self.get_current_lobby_id())
    
    def get_current_location_id(self):
        return self.session.get(self._current_location_id)
    
    def set_current_location_id(self, location_id):
        self.session[self._current_location_id] = location_id
    
    def get_current_location(self):
        return get_location_by_id(location_id=self.get_current_location_id())
    
    @staticmethod
    def get_session_manager(request: HttpRequest) -> "SessionManager":
        return SessionManager(session=request.session)
