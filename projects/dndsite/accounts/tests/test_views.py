import pytest
from django.contrib.auth.models import User

@pytest.mark.django_db  
class TestRegisterView:
    def test_register_page_rendered(self):
        pass
    
@pytest.mark.django_db  
class TestLoginView:
    def test_login_page_rendered(self):
        pass
