import pytest
from django.contrib.auth.models import User
from lobby.models import Lobby, DefaultRoles, LobbyRole
from characters.models import Character, EntityBase, CharacterState, CharacterPosition
from characters.models import CharacterSpells, CharacterSkills
from location.models import Location
from service.placement_services import place_character
@pytest.mark.django_db  
class TestLocationServices:
    def test_add_character_to_location(self):
        user = User.objects.create_user(username='testuser', password='password')
        entity_base = EntityBase.objects.create(entity_base_name='Human Warrior')
        
        character = Character.objects.create(
            user=user, character_name='TestChar', entity_base=entity_base
        )

