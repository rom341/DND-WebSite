"""Live updates of an open battle page."""
import json

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from battlefield.serializers import LocationSerializer
from service.location_services import get_location_by_id


def get_group_name(lobby_id: int) -> str:
    return f"lobby_{lobby_id}"


def broadcast_location(location_id: int) -> None:
    """Send the current state of a location to every open page of its lobby. Call it after the change is saved."""
    location = get_location_by_id(location_id)
    if location is None:
        return
    # Built once here, not once per connected player
    message = json.dumps(LocationSerializer(location).data)
    async_to_sync(get_channel_layer().group_send)(
        get_group_name(location.lobby_id), {'type': 'send_map_update', 'message': message}
    )
