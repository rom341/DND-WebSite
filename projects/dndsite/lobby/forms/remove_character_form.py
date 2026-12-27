from django import forms

from characters.models import Character


class RemoveCharacterForm(forms.Form):
    character = forms.ModelChoiceField(queryset=Character.objects.none(), label="Character")

    def __init__(self, *args, **kwargs):
        available_characters = kwargs.pop("available_characters", Character.objects.none())
        super().__init__(*args, **kwargs)
        self.fields['character'].queryset = available_characters
