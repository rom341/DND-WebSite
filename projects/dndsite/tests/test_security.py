"""Who may use the API, and the settings that protect the public site."""
import json
import os
import subprocess
import sys

import pytest
from django.conf import settings
from django.test import Client
from django.urls import URLPattern, get_resolver

from location.models import Location
from tests.test_game_access import game, http  # noqa: F401 (game is a fixture)

USERS = ["anonymous", "stranger", "player", "gm"]


def client_for(game, username):
    return Client() if username == "anonymous" else http(getattr(game, username), game.lobby)


def post_json(client, url, data):
    return client.post(url, json.dumps(data), content_type="application/json")


@pytest.mark.django_db
@pytest.mark.parametrize("username,status", zip(USERS, [403, 403, 200, 200]))
@pytest.mark.parametrize("url", [
    "/lobby/get_lobby/{lobby}/", "/lobby/get_locations_for_lobby/{lobby}/",
    "/battlefield/get_location/{location}/", "/battlefield/get_character_positions_in_location/{location}/",
])
def test_only_members_read_game_data(game, url, username, status):
    url = url.format(lobby=game.lobby.id, location=game.location.id)
    assert client_for(game, username).get(url).status_code == status


@pytest.mark.django_db
@pytest.mark.parametrize("url", [
    "/lobby/get_lobby/99999/", "/lobby/get_locations_for_lobby/99999/",
    "/battlefield/get_location/99999/", "/battlefield/get_character_positions_in_location/99999/",
])
def test_missing_objects_look_like_foreign_ones(game, url):
    assert http(game.gm, game.lobby).get(url).status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize("username,status", zip(USERS, [403, 403, 403, 200]))
def test_only_gm_creates_locations(game, username, status):
    data = {"lobbyId": game.lobby.id, "locationName": "Cave", "locationRowsCount": 7, "locationColumnsCount": 8}
    assert post_json(client_for(game, username), "/battlefield/create_location_api/", data).status_code == status
    assert Location.objects.filter(name="Cave").exists() == (status == 200)


@pytest.mark.django_db
def test_account_description_and_api_docs_are_not_public(game):
    assert Client().get(f"/api/accounts/description/{game.gm.id}").status_code == 404
    for url in ("/api/docs", "/api/openapi.json"):
        assert Client().get(url).status_code == 302
        assert http(game.player, game.lobby).get(url).status_code == 302


@pytest.mark.django_db
def test_registration_login_and_logout_still_work():
    client = Client()
    user = {"username": "new", "password": "Long-pass-1", "email": "a@example.com", "first_name": "", "last_name": ""}
    assert post_json(client, "/api/accounts/register", user).status_code == 200
    assert client.get("/lobby/").status_code == 200
    assert client.post("/api/accounts/logout").status_code == 200
    assert client.get("/battlefield/get_location/1/").status_code == 403
    assert post_json(client, "/api/accounts/login", user).status_code == 200
    assert client.get("/lobby/").status_code == 200


@pytest.mark.django_db
def test_changing_requests_need_a_csrf_token(game):
    client = Client(enforce_csrf_checks=True)
    client.force_login(game.gm)
    assert client.post("/api/accounts/logout").status_code == 403
    assert post_json(client, "/api/location/add_character_to_location", {}).status_code == 403
    assert post_json(client, "/battlefield/create_location_api/", {}).status_code == 403


PUBLIC = {"", "accounts/main_page/", "accounts/login/", "accounts/register/", "api/accounts/login", "api/accounts/register", "api/"}


@pytest.mark.django_db
def test_every_other_url_is_closed_to_anonymous_users():
    """A new URL fails here until it asks for a login or is added to PUBLIC on purpose."""
    def urls(patterns, prefix=""):
        for item in patterns:
            route = prefix + str(item.pattern)
            if isinstance(item, URLPattern):
                yield route
            elif not route.startswith("admin/"):
                yield from urls(item.url_patterns, route)

    checked, open_urls = 0, []
    for route in set(urls(get_resolver().url_patterns)) - PUBLIC:
        url = "/" + route.replace("<int:lobby_id>", "1").replace("<int:location_id>", "1")
        assert "<" not in url
        checked += 1
        for method in ("get", "post"):
            if getattr(Client(), method)(url).status_code not in (302, 401, 403, 405):
                open_urls.append((method, url))
    assert checked > 15
    assert open_urls == []


@pytest.mark.parametrize("value,debug", [(None, False), ("0", False), ("typo", False), ("1", True), ("True", True)])
def test_debug_is_off_unless_asked_for(value, debug):
    env = {key: text for key, text in os.environ.items() if key != "DJANGO_DEBUG"}
    if value is not None:
        env["DJANGO_DEBUG"] = value
    code = "import dndsite.settings as s; print(s.DEBUG, s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE)"
    result = subprocess.run([sys.executable, "-c", code], cwd=settings.BASE_DIR, env=env, capture_output=True, text=True)
    assert result.stdout.split() == [str(debug), str(not debug), str(not debug)], result.stderr


def test_static_files_are_served_without_debug():
    response = Client().get("/static/core/vendor/bootstrap/css/bootstrap.css")
    assert not settings.DEBUG
    assert (response.status_code, response.headers["Content-Type"].split(";")[0]) == (200, "text/css")
