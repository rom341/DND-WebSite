"""Acceptance criteria of the service-layer refactoring (approved 2026-12-26):

1. /battlefield/ and "My characters" return 200 for the GM and for a player.
2. The owner moves their own character and the GM moves any character of the lobby; a stranger,
   an anonymous user and a move outside the map are refused and the position does not change.
3. Healing adds N up to the maximum, damage subtracts N.
4. The creator of a lobby gets the GM role.
"""
import json
from types import SimpleNamespace

import pytest
from asgiref.sync import async_to_sync
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser, User
from django.test import Client

from battlefield.routing import websocket_urlpatterns
from characters.models import Character, CharacterPosition, CharacterState, EntityBase, HealActionType
from lobby.models import LobbyMembershipUser, LobbyRole
from location.models import Location
from service import lobby_services
from service.character_services import change_health, get_characters_available_for_user_in_location

pytestmark = pytest.mark.django_db


def place(user, name, lobby, location, row, column):
    character = Character.objects.create(
        user=user, character_name=name, entity_base=EntityBase.objects.create(entity_base_name=name),
        movement_speed=30, max_hit_points=20,
    )
    state = CharacterState.objects.create(character=character, lobby=lobby, current_hit_points=10)
    CharacterPosition.objects.create(character_state=state, location=location, row=row, column=column)
    return character


@pytest.fixture
def game():
    gm, player, other, stranger = (
        User.objects.create_user(name) for name in ("gm", "player", "other", "stranger")
    )
    lobby = lobby_services.create_lobby_with_gm(gm, "A")
    lobby_services.add_user_as_player_to_lobby(player, lobby)
    lobby_services.add_user_as_player_to_lobby(other, lobby)
    foreign_lobby = lobby_services.create_lobby_with_gm(stranger, "B")
    location = Location.objects.create(name="LA", lobby=lobby, rows_count=5, columns_count=5)
    foreign_location = Location.objects.create(name="LB", lobby=foreign_lobby)
    return SimpleNamespace(
        gm=gm, player=player, other=other, stranger=stranger, lobby=lobby, foreign_lobby=foreign_lobby,
        location=location, foreign_location=foreign_location,
        gm_character=place(gm, "gm_character", lobby, location, 0, 0),
        player_character=place(player, "player_character", lobby, location, 2, 2),
    )


def http(user, lobby, location=None):
    client = Client()
    client.force_login(user)
    session = client.session
    session["current_lobby_id"] = lobby.id
    if location:
        session["current_location_id"] = location.id
    session.save()
    return client


def position(character):
    return CharacterPosition.objects.values_list("row", "column").get(character_state__character=character)


def ws_send(user, lobby_id, *messages):
    """Send messages over one socket; return the replies, or None when the connection is refused."""
    async def run():
        socket = WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/battlefield/{lobby_id}/")
        socket.scope["user"] = user
        connected, _ = await socket.connect()
        if not connected:
            return None
        replies = []
        for message in messages:
            await socket.send_to(text_data=message)
            replies.append(await socket.receive_from())
        await socket.disconnect()
        return replies
    return async_to_sync(run)()


def move(game, character, row, column, location=None):
    return json.dumps({
        "row": row, "column": column, "name": character.id,
        "current_location_id": (location or game.location).id,
    })


# 1. Pages

@pytest.mark.parametrize("username", ["gm", "player"])
@pytest.mark.parametrize("url", ["/battlefield/", "/characters/my_characters_list/", "/lobby/"])
def test_pages_open(game, username, url):
    assert http(getattr(game, username), game.lobby).get(url).status_code == 200


def test_battlefield_is_refused_to_non_member(game):
    assert http(game.stranger, game.lobby).get("/battlefield/").status_code == 403


def test_battlefield_ignores_location_of_another_lobby(game):
    response = http(game.stranger, game.foreign_lobby, game.location).get("/battlefield/")
    assert response.status_code == 200
    assert response.context["current_location"] == game.foreign_location
    assert not response.context["character_positions"].exists()


def test_location_api_and_select_location(game):
    client = http(game.gm, game.lobby, game.location)
    assert len(client.get(f"/api/location/{game.location.id}").json()["character_positions"]) == 2
    assert client.post("/battlefield/select_location/", {"location_id": game.location.id}).status_code == 204


def test_gm_sees_all_characters_and_player_only_own(game):
    assert get_characters_available_for_user_in_location(game.gm, game.location).count() == 2
    assert list(get_characters_available_for_user_in_location(game.player, game.location)) == [game.player_character]


# 2. Movement

@pytest.mark.parametrize("username", ["gm", "player"])
def test_owner_and_gm_move_character(game, username):
    replies = ws_send(getattr(game, username), game.lobby.id, move(game, game.player_character, "2", "3"))
    assert json.loads(replies[0])["id"] == game.location.id
    assert position(game.player_character) == (2, 3)


def test_other_player_cannot_move_character(game):
    assert "cannot move" in ws_send(game.other, game.lobby.id, move(game, game.player_character, 2, 3))[0]
    assert position(game.player_character) == (2, 2)


def test_connection_refused_to_anonymous_stranger_and_missing_lobby(game):
    message = move(game, game.player_character, 2, 3)
    assert ws_send(AnonymousUser(), game.lobby.id, message) is None
    assert ws_send(game.stranger, game.lobby.id, message) is None
    assert ws_send(game.gm, 999999, message) is None
    assert position(game.player_character) == (2, 2)


def test_character_cannot_be_moved_through_another_lobby(game):
    assert "not found" in ws_send(game.stranger, game.foreign_lobby.id, move(game, game.player_character, 2, 3))[0]
    assert position(game.player_character) == (2, 2)


@pytest.mark.parametrize("row,column,allowed", [
    (0, 1, True), (4, 1, True), (-1, 1, False), (5, 1, False),
    (1, 0, True), (1, 4, True), (1, -1, False), (1, 5, False),
])
def test_map_limits(game, row, column, allowed):
    reply = ws_send(game.player, game.lobby.id, move(game, game.player_character, row, column))[0]
    assert ("outside the map" in reply) is not allowed
    assert position(game.player_character) == ((row, column) if allowed else (2, 2))


def test_occupied_cell_and_speed(game):
    Character.objects.filter(id=game.player_character.id).update(movement_speed=20)
    assert "occupied" in ws_send(game.player, game.lobby.id, move(game, game.player_character, 0, 0))[0]
    Character.objects.filter(id=game.player_character.id).update(movement_speed=15)
    assert "speed" in ws_send(game.player, game.lobby.id, move(game, game.player_character, 0, 0))[0]
    assert position(game.player_character) == (2, 2)


def test_bad_messages_do_not_close_the_socket(game):
    bad = ["not json", "[]", "null", "{}", "[" * 200000, move(game, game.player_character, "abc", 1),
           move(game, game.player_character, 1e400, 1), move(game, SimpleNamespace(id=10**30), 1, 1)]
    replies = ws_send(game.player, game.lobby.id, *bad, move(game, game.player_character, 2, 3))
    assert all("alert-danger" in reply for reply in replies[:-1])
    assert position(game.player_character) == (2, 3)


# 3. Health

@pytest.mark.parametrize("action,value,expected", [
    (HealActionType.Heal, 5, 15), (HealActionType.Heal, 10, 20), (HealActionType.Heal, 11, 20),
    (HealActionType.Damage, 5, 5), (HealActionType.Damage, 0, 10), (HealActionType.Damage, 99999, -10000),
])
def test_heal_view(game, action, value, expected):
    response = http(game.player, game.lobby, game.location).post("/characters/heal_character/", {
        "character": game.player_character.id, "heal_action_type": action, "health_value": value})
    assert response.status_code == 200
    assert game.player_character.states.get().current_hit_points == expected


def test_heal_keeps_hit_points_above_maximum(game):
    state = game.player_character.states.get()
    state.current_hit_points = 25
    state.save()
    assert change_health(state, 5, HealActionType.Heal).current_hit_points == 25


def test_player_cannot_damage_foreign_character(game):
    client = http(game.player, game.lobby, game.location)
    data = {"character": game.gm_character.id, "heal_action_type": HealActionType.Damage, "health_value": 5}
    assert client.post("/characters/heal_character/", data).status_code == 400
    assert client.get("/characters/heal_character/").status_code == 400
    assert game.gm_character.states.get().current_hit_points == 10


# 4. Lobby, roles, adding characters

def test_lobby_creator_becomes_gm():
    user = User.objects.create_user("creator")
    client = Client()
    client.force_login(user)
    response = client.post("/lobby/", {"action": "create", "lobby_name": "New"})
    assert response.url == "/battlefield/"
    assert LobbyMembershipUser.objects.get(user=user, lobby__name="New").role.name == "GM"
    assert client.get("/battlefield/").status_code == 200


def test_player_is_added_when_player_role_is_missing(game):
    LobbyMembershipUser.objects.filter(role__name="Player").delete()
    LobbyRole.objects.filter(name="Player").delete()
    response = http(game.gm, game.lobby).post(
        "/api/lobby/add_user", {"lobbyId": game.lobby.id, "selectedUserId": game.player.id}, content_type="application/json")
    assert response.status_code == 200
    assert LobbyMembershipUser.objects.get(user=game.player).role.name == "Player"


def test_gm_adds_npc(game):
    data = {"entity_base": game.gm_character.entity_base_id, "location": game.location.id, "count": 2,
            "max_hit_points": 9, "armor_class": 10, "movement_speed": 30}
    assert http(game.gm, game.lobby).post("/lobby/add_npc_to_lobby/", data).status_code == 200
    npcs = Character.objects.filter(is_npc=True, states__lobby=game.lobby, states__position__location=game.location)
    assert [npc.max_hit_points for npc in npcs] == [9, 9]
    assert http(game.gm, game.lobby).post("/lobby/add_npc_to_lobby/", {}).status_code == 400
    assert http(game.player, game.lobby).post("/lobby/add_npc_to_lobby/", data).status_code == 403


def add_character(client, character, location, row, column):
    return client.post("/api/location/add_character", {
        "lobbyId": int(client.session["current_lobby_id"]), "characterId": character.id, "locationId": location.id,
        "targetRow": row, "targetColumn": column}, content_type="application/json")


def test_gm_adds_character(game):
    character = Character.objects.create(user=game.player, character_name="new")
    client = http(game.gm, game.lobby)
    assert add_character(client, character, game.location, 1, 3).status_code == 200
    assert position(character) == (1, 3)
    assert add_character(client, character, game.foreign_location, 1, 3).status_code == 400
