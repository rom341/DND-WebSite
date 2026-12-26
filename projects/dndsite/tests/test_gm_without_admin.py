"""The admin panel works only on the server computer, so the GM runs the game without it."""
import pytest
from django.contrib.auth.models import User
from django.test import Client

from characters.models import Character, CharacterPosition, EntityBase
from tests.test_game_access import game, http, place  # noqa: F401 (game is a fixture)

pytestmark = pytest.mark.django_db

ADMIN_URLS = ["/admin", "/admin/", "/admin/login/", "/admin/auth/user/"]


def admin_client():
    client = Client()
    client.force_login(User.objects.create_superuser("boss"))
    return client


@pytest.mark.parametrize("host", ["127.0.0.1", "127.0.0.1:8000"])
def test_admin_opens_on_the_server_computer(host):
    assert admin_client().get("/admin/auth/user/", headers={"host": host}).status_code == 200


@pytest.mark.parametrize("url", ADMIN_URLS)
@pytest.mark.parametrize("request_data", [
    {"headers": {"host": "www.lectum.uk"}},  # the public name, even without Cloudflare headers
    {"headers": {"host": "127.0.0.1", "CF-Connecting-IP": "127.0.0.1"}},
    {"headers": {"host": "127.0.0.1", "CF-Ray": "x"}},
    {"headers": {"host": "127.0.0.1", "X-Forwarded-For": "127.0.0.1"}},
    {"headers": {"host": "127.0.0.1"}, "REMOTE_ADDR": "192.168.0.5"},  # another computer of the home network
])
def test_admin_does_not_exist_for_everyone_else(url, request_data):
    client = admin_client()
    assert client.get(url, **request_data).status_code == 404
    assert client.post(url, {"username": "boss"}, **request_data).status_code == 404


def test_admin_link_is_shown_only_where_it_works():
    client = admin_client()
    assert "Admin Panel" in client.get("/", headers={"host": "127.0.0.1"}).content.decode()
    assert "Admin Panel" not in client.get("/", headers={"host": "www.lectum.uk"}).content.decode()


# NPCs

def npc_form(game, **change):
    data = {"entity_base": game.player_character.entity_base_id, "location": game.location.id, "count": 2,
            "max_hit_points": 12, "armor_class": 15, "movement_speed": 40}
    return {key: value for key, value in {**data, **change}.items() if value is not None}


def test_gm_sets_the_numbers_of_an_npc(game):
    assert http(game.gm, game.lobby).post("/lobby/add_npc_to_lobby/", npc_form(game)).status_code == 200
    npcs = Character.objects.filter(is_npc=True)
    assert set(npcs.values_list("max_hit_points", "armor_class", "movement_speed")) == {(12, 15, 40)}
    assert [npc.states.get().current_hit_points for npc in npcs] == [12, 12]


def test_gm_creates_an_npc_without_a_template(game):
    data = npc_form(game, entity_base=None, new_name=" Goblin ")
    assert http(game.gm, game.lobby).post("/lobby/add_npc_to_lobby/", data).status_code == 200
    base = EntityBase.objects.get(entity_base_name="Goblin")
    assert set(Character.objects.filter(is_npc=True).values_list("character_name", "entity_base")) == {
        ("npc_Goblin 1", base.id), ("npc_Goblin 2", base.id)}


@pytest.mark.parametrize("change", [
    {"entity_base": None}, {"entity_base": None, "new_name": "  "}, {"new_name": "both"}, {"max_hit_points": 0},
    {"max_hit_points": None}, {"armor_class": -1}, {"movement_speed": "x"}, {"entity_base": None, "new_name": "x", "count": 26},
])
def test_wrong_npc_form_creates_nothing(game, change):
    bases = EntityBase.objects.count()
    response = http(game.gm, game.lobby).post("/lobby/add_npc_to_lobby/", npc_form(game, **change))
    assert (response.status_code, bool(response.content)) == (400, True)
    assert not Character.objects.filter(is_npc=True).exists()
    assert EntityBase.objects.count() == bases


# Removing from the map

def remove(user, game, character_id):
    return http(user, game.lobby, game.location).post("/lobby/remove_character/", {"character": character_id}).status_code


def test_removed_npc_is_deleted(game):
    http(game.gm, game.lobby).post("/lobby/add_npc_to_lobby/", npc_form(game))
    first, second = Character.objects.filter(is_npc=True)
    assert remove(game.gm, game, first.id) == 200
    assert list(Character.objects.filter(is_npc=True)) == [second]
    assert EntityBase.objects.filter(id=game.player_character.entity_base_id).exists()


def test_removed_player_character_keeps_its_data(game):
    assert remove(game.gm, game, game.player_character.id) == 200
    assert not CharacterPosition.objects.filter(character_state__character=game.player_character).exists()
    assert game.player_character.states.get().current_hit_points == 10
    data = {"character_id": game.player_character.id, "location_id": game.location.id, "target_row": 3, "target_column": 3}
    assert http(game.gm, game.lobby).post("/lobby/add_character_to_lobby/", data).status_code == 200
    assert game.player_character.states.get().current_hit_points == 10


def test_only_gm_removes_and_only_from_the_current_location(game):
    foreign = place(game.stranger, "foreign", game.foreign_lobby, game.foreign_location, 0, 0)
    assert remove(game.player, game, game.player_character.id) == 403
    assert remove(game.gm, game, foreign.id) == 400
    assert remove(game.gm, game, "abc") == 400
    assert CharacterPosition.objects.count() == 3


def test_remove_tab_is_only_for_the_gm(game):
    assert "remove-char-tab" in http(game.gm, game.lobby).get("/battlefield/").content.decode()
    assert "remove-char-tab" not in http(game.player, game.lobby).get("/battlefield/").content.decode()
