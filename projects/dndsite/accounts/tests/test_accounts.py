import pytest
from django.contrib.auth.models import User

@pytest.mark.django_db  
class TestAccountModels:
    def test_user_creation(self):
        user = User.objects.create_user(username='test', password='pass')
        assert user.username == 'test'
