"""Every change of a battle reaches the open pages of the lobby."""
import json

import pytest
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from characters.models import Character
from location.models import Location
from service.battle_events import broadcast_location, get_group_name
from tests.test_game_access import game, http, move, ws_send  # noqa: F401 (game is a fixture)

pytestmark = pytest.mark.django_db


@pytest.fixture
def received(game):
    """Messages that a page of the lobby gets, collected after the test actions."""
    layer = get_channel_layer()
    async_to_sync(layer.group_add)(get_group_name(game.lobby.id), "page")

    def collect():
        messages = []
        while not layer.channels["page"].empty():
            messages.append(json.loads(layer.channels["page"].get_nowait()[1]["message"]))
        return messages
    yield collect
    async_to_sync(layer.group_discard)(get_group_name(game.lobby.id), "page")


def test_healing_is_sent(game, received):
    data = {"character": game.player_character.id, "heal_action_type": 1, "health_value": 3}
    http(game.player, game.lobby, game.location).post("/characters/heal_character/", data)
    [location] = received()
    assert location["id"] == game.location.id
    assert sorted(p["character_state"]["current_hit_points"] for p in location["character_positions"]) == [10, 13]


def test_new_npcs_and_characters_are_sent(game, received):
    client = http(game.gm, game.lobby)
    client.post("/lobby/add_npc_to_lobby/", {
        "entity_base": game.player_character.entity_base_id, "location": game.location.id, "count": 2,
        "max_hit_points": 9, "armor_class": 10, "movement_speed": 30})
    [location] = received()
    assert len(location["character_positions"]) == 4
    new = Character.objects.create(user=game.player, character_name="new")
    client.post("/api/location/add_character", json.dumps({
        "lobbyId": game.lobby.id, "characterId": new.id, "locationId": game.location.id, "targetRow": 4, "targetColumn": 4,
    }), content_type="application/json")
    [location] = received()
    assert len(location["character_positions"]) == 5


def test_refused_action_sends_nothing(game, received):
    http(game.gm, game.lobby).post("/lobby/add_npc_to_lobby/", {"count": 1})
    broadcast_location(99999)
    assert received() == []


def test_message_is_built_once_for_all_players(game, received, django_assert_max_num_queries):
    with django_assert_max_num_queries(4):
        broadcast_location(game.location.id)
    assert len(received()) == 1


def test_mover_gets_the_new_position(game):
    [reply] = ws_send(game.player, game.lobby.id, move(game, game.player_character, 3, 3))
    assert (3, 3) in [(p["row"], p["column"]) for p in json.loads(reply)["character_positions"]]


LOBBY_CHANGED = {"event": "LOBBY_CHANGED"}


def post_json(user, game, url, data):
    return http(user, game.lobby).post(url, {"lobbyId": game.lobby.id, **data}, content_type="application/json").status_code


def test_new_location_and_member_are_announced(game, received):
    location = {"locationName": "Cave", "locationRowsCount": 5, "locationColumnsCount": 5}
    assert post_json(game.gm, game, "/api/location/create", location) == 200
    assert received() == [LOBBY_CHANGED]
    assert post_json(game.gm, game, "/api/lobby/add_user", {"selectedUserId": game.stranger.id}) == 200
    assert received() == [LOBBY_CHANGED]


def test_refused_lobby_change_is_not_announced(game, received):
    location = {"locationName": "Cave", "locationRowsCount": 101, "locationColumnsCount": 5}
    assert post_json(game.gm, game, "/api/location/create", location) == 400
    assert post_json(game.player, game, "/api/location/create", {**location, "locationRowsCount": 5}) == 403
    assert post_json(game.gm, game, "/api/lobby/add_user", {"selectedUserId": game.player.id}) == 400
    assert received() == []


def test_page_lists_all_locations_and_marks_the_open_one(game):
    second = Location.objects.create(name="Cave", lobby=game.lobby, rows_count=3, columns_count=4)
    html = http(game.player, game.lobby, second).get("/battlefield/").content.decode()
    assert f'<option value="{game.location.id}">LA (5X5)</option>' in html
    assert f'<option value="{second.id}" selected>Cave (3X4)</option>' in html
