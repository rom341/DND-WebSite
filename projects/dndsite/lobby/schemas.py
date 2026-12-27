from ninja import ModelSchema, Schema

from lobby.models import Lobby
from location.schemas import LocationSchema


class LobbySchema(ModelSchema):
    locations: list[LocationSchema]

    class Meta:
        model = Lobby
        fields = "__all__"


class AddUserSchema(Schema):
    lobbyId: int
    selectedUserId: int
