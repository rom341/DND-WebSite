"""Rules added while closing the open items of the code review."""
import json
import os
import subprocess
import sys

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext

from characters.models import Character, CharacterPosition
from lobby.models import Lobby
from location.models import Location
from tests.test_game_access import game, http, place, position  # noqa: F401 (game is a fixture)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def clean_cache(settings):
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # many logins, only the speed matters
    cache.clear()
    yield
    cache.clear()


def login(username, password, ip="1.1.1.1"):
    return Client().post("/api/accounts/login", json.dumps({"username": username, "password": password}),
                         content_type="application/json", headers={"CF-Connecting-IP": ip})


# S5: attempts to log in

def test_login_is_blocked_after_many_failures_only_for_that_address_and_name():
    User.objects.create_user("known", password="right")
    User.objects.create_user("other", password="right")
    assert [login("known", "bad").status_code for _ in range(10)] == [401] * 10
    blocked = login("KNOWN", "right")
    assert (blocked.status_code, "Too many" in blocked.json()["detail"]) == (429, True)
    assert login("other", "right").status_code == 200
    assert login("known", "right", ip="2.2.2.2").status_code == 200


def test_successful_login_resets_the_counter():
    User.objects.create_user("known", password="right")
    for _ in range(3):
        assert [login("known", "bad").status_code for _ in range(9)] == [401] * 9
        assert login("known", "right").status_code == 200


def test_admin_login_has_the_same_limit():
    def post(password):
        data = {"username": "boss", "password": password}
        return Client().post("/admin/login/", data, headers={"host": "127.0.0.1"}).status_code

    User.objects.create_superuser("boss", password="right")
    assert [post("bad") for _ in range(10)] == [200] * 10
    assert post("right") == 200  # the login form again, a success is 302
    cache.clear()
    assert post("right") == 302


# S11, S12

def test_big_import_file_is_refused(game):
    file = SimpleUploadedFile("hero.json", b'{"data": "' + b"x" * 1024 * 1024 + b'"}')
    response = http(game.player, game.lobby).post("/characters/upload_json/", {"json_file": file})
    assert "too big" in str(response.context["upload_json_files_form"].errors)


def test_players_do_not_get_the_tools_of_the_gm(game):
    gm = http(game.gm, game.lobby).get("/battlefield/")
    player = http(game.player, game.lobby).get("/battlefield/")
    for name in ("add_user_form", "add_character_form", "add_npc_form", "create_location_form"):
        assert (gm.context[name] is None, player.context[name] is None) == (False, True)
    for tab in ("add-user-tab", "add-char-tab", "add-npc-tab", "create-location-tab"):
        assert (tab in gm.content.decode(), tab in player.content.decode()) == (True, False)
    assert "stranger" not in player.content.decode()
    assert "heal-char-tab" in player.content.decode()


# B18 and placement

def add_npcs(game, count, location=None):
    data = {"entity_base": game.player_character.entity_base_id, "location": (location or game.location).id, "count": count,
            "max_hit_points": 9, "armor_class": 10, "movement_speed": 30}
    return http(game.gm, game.lobby).post("/lobby/add_npc_to_lobby/", data).status_code


def test_npcs_get_free_cells_different_names_and_can_move(game):
    assert add_npcs(game, 3) == 200
    assert add_npcs(game, 2) == 200
    cells = list(CharacterPosition.objects.filter(location=game.location).values_list("row", "column"))
    assert (len(cells), len(set(cells))) == (7, 7)
    npcs = Character.objects.filter(is_npc=True)
    assert sorted(npcs.values_list("character_name", flat=True)) == [f"npc_player_character {n}" for n in range(1, 6)]
    assert all(npc.movement_speed == 30 for npc in npcs)


def test_npcs_that_do_not_fit_are_not_created(game):
    small = Location.objects.create(name="S", lobby=game.lobby, rows_count=1, columns_count=2)
    assert add_npcs(game, 3, small) == 400
    assert not Character.objects.filter(is_npc=True).exists()
    assert add_npcs(game, 2, small) == 200


def test_character_is_not_placed_on_an_occupied_cell(game):
    new = Character.objects.create(user=game.player, character_name="new")
    data = {"character_id": new.id, "location_id": game.location.id, "target_row": 2, "target_column": 2}
    response = http(game.gm, game.lobby).post("/lobby/add_character_to_lobby/", data)
    assert (response.status_code, response.content) == (400, b"Position occupied")
    assert not new.states.exists()


# Lobby choice and wrong ids

@pytest.mark.parametrize("lobby_id", ["abc", "", "99999", "9" * 30, "foreign"])
def test_wrong_lobby_is_not_stored(game, lobby_id):
    client = http(game.player, game.lobby)
    data = {"action": "select", "lobby_id": game.foreign_lobby.id if lobby_id == "foreign" else lobby_id}
    assert client.post("/lobby/", data).url == "/lobby/"
    assert client.get("/battlefield/").status_code == 200


@pytest.mark.parametrize("name", ["", "A", "x" * 101])
def test_wrong_lobby_name_is_explained(game, name):
    response = http(game.player, game.lobby).post("/lobby/", {"action": "create", "lobby_name": name}, follow=True)
    message = str(list(response.context["messages"])[0])
    assert "constraint" not in message.lower() and message
    assert Lobby.objects.count() == 2


@pytest.mark.parametrize("value", ["abc", None, 10**30, [], {}])
def test_wrong_ids_are_not_server_errors(game, value):
    client = http(game.gm, game.lobby)

    def status(url, data):
        return client.post(url, json.dumps(data), content_type="application/json").status_code
    assert status("/api/lobby/add_user_to_lobby/", {"lobbyId": value, "selectedUserId": game.stranger.id}) == 405
    assert status("/api/lobby/add_user_to_lobby/", {"lobbyId": game.lobby.id, "selectedUserId": value}) == 404
    data = {"lobbyId": value, "locationName": "x", "locationRowsCount": 5, "locationColumnsCount": 5}
    assert status("/battlefield/create_location_api/", data) == 400
    data = {"lobbyId": game.lobby.id, "characterId": value, "locationId": game.location.id, "targetRow": 1, "targetColumn": 1}
    assert status("/api/location/add_character_to_location", data) in (404, 422)


def test_user_is_added_once(game):
    response = http(game.gm, game.lobby).post(
        "/api/lobby/add_user_to_lobby/", {"lobbyId": game.lobby.id, "selectedUserId": game.player.id})
    assert response.status_code == 400


# P1: the number of queries does not depend on the number of characters

@pytest.mark.parametrize("url", [
    "/lobby/get_lobby/{0}/", "/lobby/get_locations_for_lobby/{0}/", "/battlefield/get_location/{1}/",
    "/battlefield/get_character_positions_in_location/{1}/", "/battlefield/",
])
def test_queries_do_not_grow_with_characters(game, url):
    client = http(game.player, game.lobby)
    url = url.format(game.lobby.id, game.location.id)

    def count():
        with CaptureQueriesContext(connection) as queries:
            assert client.get(url).status_code == 200
        return len(queries)
    count()  # the first request also saves the session
    before = count()
    for column in range(5):
        place(game.player, f"extra{column}", game.lobby, game.location, 3, column)
    assert count() == before


# R2, R5

def test_asgi_application_starts_without_runserver(tmp_path):
    env = {**os.environ, "DJANGO_BACKUP_DIR": str(tmp_path)}  # never the real backups
    result = subprocess.run([sys.executable, "-c", "import dndsite.asgi"], cwd=settings.BASE_DIR, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_database_locks_before_a_move_is_checked():
    assert settings.DATABASES["default"]["OPTIONS"]["transaction_mode"] == "IMMEDIATE"
