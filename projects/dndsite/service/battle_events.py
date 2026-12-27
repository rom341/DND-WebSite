"""Live updates of an open battle page."""
import json

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from location.schemas import LocationSchema
from service.location_services import get_location_by_id


def get_group_name(lobby_id: int) -> str:
    return f"lobby_{lobby_id}"


def broadcast_location(location_id: int) -> None:
    """Send the current state of a location to every open page of its lobby. Call it after the change is saved."""
    location = get_location_by_id(location_id)
    if location is None:
        return
    # Built once here, not once per connected player
    message = LocationSchema.from_orm(location).model_dump_json()
    _send_to_lobby(location.lobby_id, message)


def broadcast_lobby(lobby_id: int) -> None:
    """The list of locations or members changed: every open page of the lobby reads its lists again."""
    _send_to_lobby(lobby_id, json.dumps({'event': 'LOBBY_CHANGED'}))


def _send_to_lobby(lobby_id: int, message: str) -> None:
    async_to_sync(get_channel_layer().group_send)(
        get_group_name(lobby_id), {'type': 'send_map_update', 'message': message}
    )
