from ninja import ModelSchema, Schema

from characters.schemas import CharacterPositionSchema
from location.models import Location


class LocationSchema(ModelSchema):
    character_positions: list[CharacterPositionSchema]

    class Meta:
        model = Location
        fields = "__all__"


class CreateLocationSchema(Schema):
    lobbyId: int
    locationName: str
    locationDescription: str | None = None
    locationRowsCount: int
    locationColumnsCount: int


class AddCharacterSchema(Schema):
    lobbyId: int
    characterId: int
    locationId: int
    targetRow: int
    targetColumn: int
