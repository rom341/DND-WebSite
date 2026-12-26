"""The battle page: choosing a location, healing and adding NPCs."""
import re

import pytest

from characters.models import Character
from location.models import Location
from tests.test_game_access import game, http  # noqa: F401 (game is a fixture)

pytestmark = pytest.mark.django_db

SELECT_URL = "/battlefield/select_location/"


def test_selected_location_is_shown_on_the_whole_page(game):
    second = Location.objects.create(name="LA2", lobby=game.lobby)
    client = http(game.player, game.lobby, game.location)
    assert client.post(SELECT_URL, {"location_id": second.id}).status_code == 204
    context = client.get("/battlefield/").context
    assert context["current_location"] == second
    assert context["character_positions"].count() == 0
    assert context["move_character_form"].fields["name"].choices == []


def test_location_can_be_selected_after_choosing_the_lobby_on_the_page(game):
    client = http(game.gm, game.foreign_lobby)
    client.post("/lobby/", {"action": "select", "lobby_id": game.lobby.id})
    assert client.post(SELECT_URL, {"location_id": game.location.id}).status_code == 204


@pytest.mark.parametrize("location_id", ["foreign", "99999", "", "abc", "9" * 30, None])
def test_wrong_location_is_refused_and_the_old_one_stays(game, location_id):
    if location_id == "foreign":
        location_id = game.foreign_location.id
    client = http(game.gm, game.lobby, game.location)
    data = {} if location_id is None else {"location_id": location_id}
    assert client.post(SELECT_URL, data).status_code == 400
    assert client.session["current_location_id"] == game.location.id


def test_location_of_own_but_not_current_lobby_is_refused(game):
    client = http(game.gm, game.lobby, game.location)
    other = client.post("/lobby/", {"action": "create", "lobby_name": "C"})
    assert other.status_code == 302
    assert client.post(SELECT_URL, {"location_id": game.location.id}).status_code == 400


def test_non_member_cannot_select_a_location(game):
    client = http(game.stranger, game.lobby)
    assert client.post(SELECT_URL, {"location_id": game.location.id}).status_code == 400


@pytest.mark.parametrize("form_id,url", [
    ("heal-character", "/characters/heal_cahracter/"), ("add-npc-to-lobby-form", "/lobby/add_npc_to_lobby/"),
])
def test_forms_post_to_their_url(game, form_id, url):
    html = http(game.gm, game.lobby).get("/battlefield/").content.decode()
    tag = re.search(rf'<form id="{form_id}"[^>]*>', html).group()
    assert 'method="post"' in tag and f'action="{url}"' in tag


def test_current_hit_points_are_shown(game):
    client = http(game.player, game.lobby, game.location)
    assert 'HP: <span class="current-hit-points">10</span>/20' in client.get("/battlefield/").content.decode()
    client.post("/characters/heal_cahracter/", {"character": game.player_character.id, "heal_action_type": 1, "health_value": 0})
    assert "HP: 20" in client.get("/characters/my_characters_list/").content.decode()


@pytest.mark.parametrize("count,status", [(1, 200), (30, 200), (31, 400), (0, 400), (-1, 400)])
def test_npc_count_is_limited(game, count, status):
    location = Location.objects.create(name="big", lobby=game.lobby)
    data = {"entity_base": game.player_character.entity_base_id, "location": location.id, "count": count,
            "max_hit_points": 9, "armor_class": 10, "movement_speed": 30}
    assert http(game.gm, game.lobby).post("/lobby/add_npc_to_lobby/", data).status_code == status
    assert Character.objects.filter(is_npc=True).count() == (count if status == 200 else 0)
