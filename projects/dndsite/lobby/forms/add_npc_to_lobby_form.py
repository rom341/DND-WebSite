from django import forms
from location.models import Location
from characters.models import EntityBase
from service import character_services as chars_service
from service.location_services import get_locations_for_lobby

MAX_NUMBER = 100_000

class AddNPCToLobbyForm(forms.Form):
    entity_base = forms.ModelChoiceField(queryset=None, required=False, label="Entity base")
    new_name = forms.CharField(max_length=100, required=False, label="or a new NPC name")
    max_hit_points = forms.IntegerField(min_value=1, max_value=MAX_NUMBER, initial=10, label="Hit points")
    armor_class = forms.IntegerField(min_value=0, max_value=MAX_NUMBER, initial=10, label="Armor class")
    movement_speed = forms.IntegerField(
        min_value=0, max_value=MAX_NUMBER, initial=chars_service.NPC_MOVEMENT_SPEED, label="Speed"
    )
    location = forms.ModelChoiceField(queryset=None, label="Location")
    count = forms.IntegerField(min_value=1, max_value=30, initial=1, label="Count")
    
    def __init__(self, *args, **kwargs):
        lobby = kwargs.pop('lobby', None)
        super().__init__(*args, **kwargs)
        if lobby:
            entities = chars_service.get_all_entity_bases()
            self.fields['entity_base'].queryset = entities
            self.fields['location'].queryset = get_locations_for_lobby(lobby)
        else:
            self.fields['entity_base'].queryset = EntityBase.objects.none()
            self.fields['location'].queryset = Location.objects.none()

    def clean(self):
        cleaned_data = super().clean()
        if 'entity_base' in self.errors or 'new_name' in self.errors:
            return cleaned_data
        if bool(cleaned_data.get('entity_base')) == bool(cleaned_data.get('new_name')):
            raise forms.ValidationError("Choose an entity base or enter a new NPC name, not both.")
        return cleaned_data
