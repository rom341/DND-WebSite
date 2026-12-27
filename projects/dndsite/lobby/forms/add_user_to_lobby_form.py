from django import forms
from django.contrib.auth.models import User

from service.lobby_services import get_users_outside_lobby

class AddUserToLobbyForm(forms.Form):
    user_id = forms.ModelChoiceField(queryset=User.objects.all(), label="User")
    
    def __init__(self, *args, **kwargs):
        lobby = kwargs.pop('lobby', None)
        super().__init__(*args, **kwargs)
        if lobby:
            self.fields['user_id'].queryset = get_users_outside_lobby(lobby)
        else:
            self.fields['user_id'].queryset = User.objects.none()