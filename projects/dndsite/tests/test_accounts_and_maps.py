"""Clear answers of login and registration, and the limits of the map size."""
import json
import re

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.test import Client
from django.urls import resolve

from battlefield.forms.create_location_form import CreateLocationForm
from location.models import Location
from tests.test_game_access import game, http  # noqa: F401 (game is a fixture)

pytestmark = pytest.mark.django_db

NEW_USER = {"username": "new", "password": "Long-pass-1", "email": "", "first_name": "", "last_name": ""}


def post_json(client, url, data):
    return client.post(url, json.dumps(data), content_type="application/json")


@pytest.mark.parametrize("credentials", [
    {"username": "known", "password": "wrong"}, {"username": "nobody", "password": "right"}, {"username": "", "password": ""},
])
def test_wrong_credentials_get_one_clear_answer(credentials):
    User.objects.create_user("known", password="right")
    client = Client()
    response = post_json(client, "/api/accounts/login", credentials)
    assert (response.status_code, response.json()) == (401, {"detail": "Wrong username or password"})
    assert "_auth_user_id" not in client.session


def test_registration_is_open_and_logs_in():
    client = Client()
    assert post_json(client, "/api/accounts/register", NEW_USER).status_code == 200
    assert client.session["_auth_user_id"] == str(User.objects.get(username="new").id)


@pytest.mark.parametrize("change,word", [
    ({"username": "taken"}, "already exists"), ({"username": ""}, "username"), ({"username": "a b"}, "username"),
    ({"email": "nope"}, "email"), ({"password": ""}, "password"),
])
def test_refused_registration_explains_why(change, word):
    User.objects.create_user("taken")
    response = post_json(Client(), "/api/accounts/register", {**NEW_USER, **change})
    assert response.status_code == 400
    assert word in response.json()["detail"].lower()
    assert User.objects.count() == 1


@pytest.mark.parametrize("rows,columns,status", [
    (1, 1, 200), (100, 100, 200), (101, 5, 400), (5, 101, 400), (0, 5, 400), (5, -3, 400), (10**9, 5, 400), ("abc", 5, 422),
])
def test_map_size_is_limited(game, rows, columns, status):
    data = {"lobbyId": game.lobby.id, "locationName": "Cave", "locationDescription": "dark",
            "locationRowsCount": rows, "locationColumnsCount": columns}
    response = post_json(http(game.gm, game.lobby), "/api/location/create", data)
    assert response.status_code == status
    assert list(Location.objects.filter(name="Cave").values_list("description", flat=True)) == (["dark"] if status == 200 else [])


@pytest.mark.parametrize("size,valid", [(100, True), (101, False), (0, False)])
def test_map_size_is_limited_in_forms(size, valid):
    """The admin panel checks a location the same way."""
    form = CreateLocationForm({"name": "Cave", "rows_count": size, "columns_count": 5})
    assert form.is_valid() == valid


def test_every_static_file_of_the_pages_exists(game):
    client = http(game.gm, game.lobby)
    pages = ["/", "/accounts/login/", "/accounts/register/", "/lobby/", "/battlefield/", "/characters/create_character/"]
    html = "".join(client.get(page).content.decode() for page in pages)
    files = set(re.findall(r'(?:src|href)="?/static/([^"\s>]+)', html))
    assert len(files) > 10
    assert [name for name in files if not finders.find(name)] == []


def test_every_api_address_in_the_scripts_exists():
    scripts = [path for path in settings.BASE_DIR.glob("*/static/**/*.js") if "vendor" not in path.parts]
    used = {address for path in scripts for address in re.findall(r"['`](/api/[^'`]+)['`]", path.read_text(encoding="utf-8"))}
    assert len(used) >= 8
    for address in used:
        resolve(re.sub(r"\$\{\w+\}", "1", address))
