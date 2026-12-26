from ninja import NinjaAPI
from ninja.security import django_auth
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import auth
from rest_framework.response import Response
from rest_framework import status
from accounts.schemas import UserDescriptionSchema, UserRegisterSchema, UserLoginSchema
from service.account_services import authenticate_user, logout_user, register_new_user


app = NinjaAPI(auth=django_auth, docs_decorator=staff_member_required)

@app.post("accounts/register", response=UserDescriptionSchema, auth=None)
def register_user(request, user: UserRegisterSchema):
    try:
        user_data = user.model_dump()
        new_user = register_new_user(**user_data)
        authenticated_user = authenticate_user(**user_data)

        auth.login(request, authenticated_user)
        return authenticated_user
    except:
        Response(status=status.HTTP_403_FORBIDDEN)

@app.post("accounts/login", response=UserDescriptionSchema, auth=None)
def login_user(request, user: UserLoginSchema):
    try:
        user_data = user.model_dump()
        authenticated_user = authenticate_user(**user_data)

        auth.login(request, authenticated_user)
        return authenticated_user
    except:
        Response(status=status.HTTP_403_FORBIDDEN)

@app.post("accounts/logout")
def logout(request):
    logout_user(request=request)