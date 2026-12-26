from django import forms
from location.models import Location
from characters.models import Character
from service.lobby_services import get_characters_available_to_add
from service.location_services import get_locations_for_lobby

class AddCharacterToGroupForm(forms.Form):
    character_id = forms.ModelChoiceField(queryset=None, label="Character")
    location_id = forms.ModelChoiceField(queryset=None, label="Location")
    target_row = forms.IntegerField(label="Target Row (Y Coordinate)")
    target_column = forms.IntegerField(label="Target Column (X Coordinate)")
    
    def __init__(self, *args, **kwargs):
        lobby = kwargs.pop('lobby', None)
        super().__init__(*args, **kwargs)
        if lobby:
            self.fields['character_id'].queryset = get_characters_available_to_add(lobby)
            self.fields['location_id'].queryset = get_locations_for_lobby(lobby)
        else:
            self.fields['character_id'].queryset = Character.objects.none()
            self.fields['location_id'].queryset = Location.objects.none()
