"""The only API of the site: every app adds its router here."""
from django.contrib.admin.views.decorators import staff_member_required
from ninja import NinjaAPI
from ninja.security import django_auth

from accounts.api import router as accounts_router
from lobby.api import router as lobby_router
from location.api import router as location_router

api = NinjaAPI(auth=django_auth, docs_decorator=staff_member_required)
api.add_router("accounts", accounts_router)
api.add_router("lobby", lobby_router)
api.add_router("location", location_router)
