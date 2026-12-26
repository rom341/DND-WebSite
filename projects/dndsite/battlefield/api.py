from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import api_view

from battlefield.serializers import CharacterPositionSerializer, LocationSerializer
from service import character_services as chars_service
from service.lobby_services import get_lobby_by_id
from service.location_services import create_location, get_location_by_id

class CharacterPositionApi(APIView):
    @api_view(('GET',))
    def get_character_positions_in_location(request, location_id=None) -> Response:
        if not location_id:
            return Response("Not valid ID", status=status.HTTP_400_BAD_REQUEST)
        
        character_positions = chars_service.get_all_character_positions_in_location_by_id(location_id=location_id)
        serializer = CharacterPositionSerializer(character_positions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @api_view(('GET',))
    def get_location(request, location_id=None) -> Response:
        if not location_id:
            return Response("Not valid ID", status=status.HTTP_400_BAD_REQUEST)
        
        location = get_location_by_id(location_id=location_id)
        serializer = LocationSerializer(location)
        return Response(serializer.data, status=status.HTTP_200_OK)
    

        
    @api_view(('POST',))
    def create_location(request) -> Response:
        lobbyId = request.data.get("lobbyId")
        locationName = request.data.get("locationName")
        locationDescription = request.data.get("locationDesription")
        locationRowsCount = request.data.get("locationRowsCount")
        locationColumnsCount = request.data.get("locationColumnsCount")

        if not lobbyId or not locationName or not locationRowsCount or not locationColumnsCount:
            return Response("Not valid data", status=status.HTTP_400_BAD_REQUEST)
        
        selectedLobby = get_lobby_by_id(lobby_id=lobbyId)
        if not selectedLobby:
            return Response("Lobby with this id does not exists", status=status.HTTP_400_BAD_REQUEST)
        
        createdLocation = create_location(
            lobby=selectedLobby,
            name=locationName,
            description=locationDescription,
            rows_count=locationRowsCount,
            columns_count=locationColumnsCount
        )
        serializer = LocationSerializer(createdLocation)
        return Response(serializer.data, status=status.HTTP_200_OK)
