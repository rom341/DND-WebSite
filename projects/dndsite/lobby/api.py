from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import api_view

from battlefield.serializers import LocationSerializer
from lobby.serializers import LobbySerializer
from service.account_services import get_user_by_id
from service.errors import GameRuleError
from service.lobby_services import add_user_as_player_to_lobby, get_lobby_by_id, get_lobby_with_characters
from service.location_services import get_locations_for_lobby_by_id
from service.role_services import is_game_master, is_lobby_member

class LobbyApi(APIView):
    @api_view(('GET',))
    def get_locations_for_lobby(request, lobby_id=None) -> Response:
        if not lobby_id:
            return Response("Not valid ID", status=status.HTTP_400_BAD_REQUEST)
        
        if not is_lobby_member(request.user, lobby_id):
            raise PermissionDenied("You are not a member of this lobby")

        locations = get_locations_for_lobby_by_id(lobby_id=lobby_id)
        serializer = LocationSerializer(locations, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @api_view(('GET',))
    def get_lobby(request, lobby_id=None) -> Response:
        if not lobby_id:
            return Response("Not valid ID", status=status.HTTP_400_BAD_REQUEST)
        
        if not is_lobby_member(request.user, lobby_id):
            raise PermissionDenied("You are not a member of this lobby")

        lobby = get_lobby_with_characters(lobby_id=lobby_id)
        serializer = LobbySerializer(lobby)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @api_view(('POST',))
    def add_user_to_lobby(request):
        lobby = get_lobby_by_id(lobby_id=request.data.get('lobbyId'))
        if lobby is None or not is_game_master(request.user, lobby.id):
            return Response("Has no GM role", status=status.HTTP_405_METHOD_NOT_ALLOWED)

        selected_user = get_user_by_id(request.data.get('selectedUserId'))
        if selected_user is None:
            return Response("User not found", status=status.HTTP_404_NOT_FOUND)
        
        try:
            add_user_as_player_to_lobby(user=selected_user, lobby=lobby)
        except GameRuleError as error:
            return Response(str(error), status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_200_OK)
