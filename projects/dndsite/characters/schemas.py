from ninja import ModelSchema

from characters.models import Character, CharacterPosition, CharacterState


class CharacterSchema(ModelSchema):
    class Meta:
        model = Character
        fields = "__all__"


class CharacterStateSchema(ModelSchema):
    character: CharacterSchema

    class Meta:
        model = CharacterState
        fields = "__all__"


class CharacterPositionSchema(ModelSchema):
    character_state: CharacterStateSchema

    class Meta:
        model = CharacterPosition
        fields = "__all__"
