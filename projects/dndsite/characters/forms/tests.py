import pytest
from django.contrib.auth.models import User
from characters.forms.create_character_form import CreateCharacterForm

@pytest.mark.django_db  
class TestCreateCharacterForm:
    def test_valid_data(self):
        pass
    
    def test_invalid_data(self):
        pass

