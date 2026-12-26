from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import api_view

from battlefield.serializers import CharacterPositionSerializer, LocationSerializer
from service import character_services as chars_service
from service.errors import GameRuleError
from service.lobby_services import get_lobby_by_id
from service.location_services import create_location, get_location_by_id, has_user_access_to_location
from service.role_services import is_game_master

def _get_location_for_member(user, location_id):
    """A missing location gets the same answer as a foreign one, so ids cannot be probed."""
    location = get_location_by_id(location_id=location_id)
    if location is None or not has_user_access_to_location(user, location):
        raise PermissionDenied("You are not a member of this lobby")
    return location


class CharacterPositionApi(APIView):
    @api_view(('GET',))
    def get_character_positions_in_location(request, location_id=None) -> Response:
        if not location_id:
            return Response("Not valid ID", status=status.HTTP_400_BAD_REQUEST)
        
        _get_location_for_member(request.user, location_id)
        character_positions = chars_service.get_all_character_positions_in_location_by_id(location_id=location_id)
        serializer = CharacterPositionSerializer(character_positions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @api_view(('GET',))
    def get_location(request, location_id=None) -> Response:
        if not location_id:
            return Response("Not valid ID", status=status.HTTP_400_BAD_REQUEST)
        
        location = _get_location_for_member(request.user, location_id)
        serializer = LocationSerializer(location)
        return Response(serializer.data, status=status.HTTP_200_OK)
    

        
    @api_view(('POST',))
    def create_location(request) -> Response:
        lobbyId = request.data.get("lobbyId")
        locationName = request.data.get("locationName")
        locationDescription = request.data.get("locationDescription")
        locationRowsCount = request.data.get("locationRowsCount")
        locationColumnsCount = request.data.get("locationColumnsCount")

        if not lobbyId or not locationName or locationRowsCount is None or locationColumnsCount is None:
            return Response("Not valid data", status=status.HTTP_400_BAD_REQUEST)
        
        selectedLobby = get_lobby_by_id(lobby_id=lobbyId)
        if not selectedLobby:
            return Response("Lobby with this id does not exists", status=status.HTTP_400_BAD_REQUEST)
        
        if not is_game_master(request.user, selectedLobby.id):
            raise PermissionDenied("Game Master privileges are required for this action")

        try:
            createdLocation = create_location(
                lobby=selectedLobby,
                name=locationName,
                description=locationDescription,
                rows_count=locationRowsCount,
                columns_count=locationColumnsCount
            )
        except GameRuleError as error:
            return Response(str(error), status=status.HTTP_400_BAD_REQUEST)
        serializer = LocationSerializer(createdLocation)
        return Response(serializer.data, status=status.HTTP_200_OK)
