from django.contrib.auth.models import User
from django.contrib import auth
from django.core.exceptions import ValidationError
from django.http import HttpRequest 

class AccountError(ValueError):
    """Login or registration is refused. The message is safe to show to the user."""


def authenticate_user(username: str, password: str, *args, **kwargs) -> User:
    user = auth.authenticate(username=username, password=password)
    if not user:
        raise AccountError("Wrong username or password")
    return user

def register_new_user(username:str, password:str, email:str, first_name:str, last_name:str, *args, **kwargs) -> User:
    if not password:
        raise AccountError("Password: This field cannot be blank.")

    user = User(
        username=User.normalize_username(username), email=User.objects.normalize_email(email),
        first_name=first_name, last_name=last_name
    )
    user.set_password(password)
    try:
        user.full_clean()
    except ValidationError as error:
        raise AccountError(" ".join(
            f"{field.capitalize()}: {' '.join(messages)}" for field, messages in error.message_dict.items()
        )) from None
    user.save()
    return user

def logout_user(request: HttpRequest):
    auth.logout(request=request)

def get_user_by_id(user_id: int):
    try:
        return User.objects.get(id=user_id)
    except User.DoesNotExist:
        return None
