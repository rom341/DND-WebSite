from ninja import Router
from ninja.errors import HttpError
from django.contrib.auth.models import auth
from accounts.schemas import UserDescriptionSchema, UserRegisterSchema, UserLoginSchema
from service.account_services import AccountError, LoginBlocked, authenticate_user, logout_user, register_new_user


router = Router()

@router.post("register", response=UserDescriptionSchema, auth=None)
def register_user(request, user: UserRegisterSchema):
    try:
        new_user = register_new_user(**user.model_dump())
    except AccountError as error:
        raise HttpError(400, str(error))

    auth.login(request, new_user)
    return new_user

@router.post("login", response=UserDescriptionSchema, auth=None)
def login_user(request, user: UserLoginSchema):
    try:
        authenticated_user = authenticate_user(request, **user.model_dump())
    except LoginBlocked as error:
        raise HttpError(429, str(error))
    except AccountError as error:
        raise HttpError(401, str(error))

    auth.login(request, authenticated_user)
    return authenticated_user

@router.post("logout")
def logout(request):
    logout_user(request=request)
