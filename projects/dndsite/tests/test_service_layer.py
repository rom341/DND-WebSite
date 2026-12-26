"""Validation of the move of game logic into service/.

"Preserved" tests describe behaviour that existed before the move and must not change.
"Fixed" tests describe rules that became shared by every entry point, or features the move repaired.
"""
import json
import re
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from characters.models import (
    Character, CharacterMoney, CharacterPosition, CharacterSkills, CharacterSpells, CharacterStats, EntityBase,
)
from lobby.models import Lobby, LobbyMembershipUser
from location.models import Location
from tests.test_game_access import game, http, position  # noqa: F401 (game is a fixture)

pytestmark = pytest.mark.django_db

ADD_CHARACTER_URL = "/api/location/add_character_to_location"
CHARACTER_FORM = {
    "entity_base_name": "Hero", "character_class": "Wizard", "mastery": 2, "level": 5, "experience_points": 700,
    "max_hit_points": 31, "armor_class": 14, "movement_speed": 25, "strength": 18, "dexterity": 11,
    "constitution": 12, "intelligence": 13, "wisdom": 14, "charisma": 15, "gold_coins": 3,
}


def post_json(client, url, data):
    return client.post(url, json.dumps(data), content_type="application/json")


def new_character(user, name="new"):
    return Character.objects.create(user=user, character_name=name, max_hit_points=7)


def add_character(client, character, lobby, location, row=1, column=1):
    return post_json(client, ADD_CHARACTER_URL, {
        "lobbyId": lobby.id, "characterId": character.id, "locationId": location.id,
        "targetRow": row, "targetColumn": column})


# Preserved: lobby, roles, locations

def test_lobby_page_lists_only_own_lobbies(game):
    assert list(http(game.player, game.lobby).get("/lobby/").context["lobbys"]) == [game.lobby]


def test_battlefield_context(game):
    context = http(game.gm, game.lobby).get("/battlefield/").context
    assert context["current_lobby"] == game.lobby
    assert context["current_location"] == game.location
    assert list(context["locations_list"]) == [game.location]
    assert {user.username for user in context["users_list"]} == {"gm", "player", "other"}
    assert context["character_positions"].count() == 2


def test_battlefield_forms_offer_the_right_choices(game):
    free = new_character(game.player, "free")
    new_character(game.stranger, "foreign")
    context = http(game.gm, game.lobby).get("/battlefield/").context
    assert list(context["add_character_form"].fields["character_id"].queryset) == [free]
    assert list(context["add_character_form"].fields["location_id"].queryset) == [game.location]
    assert list(context["add_npc_form"].fields["location"].queryset) == [game.location]
    assert list(context["add_user_form"].fields["user_id"].queryset) == [game.stranger]


def test_lobby_and_location_api(game):
    client = http(game.gm, game.lobby)
    lobby = client.get(f"/lobby/get_lobby/{game.lobby.id}/").json()
    assert (lobby["name"], [location["name"] for location in lobby["locations"]]) == ("A", ["LA"])
    locations = client.get(f"/lobby/get_locations_for_lobby/{game.lobby.id}/").json()
    assert [location["id"] for location in locations] == [game.location.id]
    location = client.get(f"/battlefield/get_location/{game.location.id}/").json()
    assert (location["name"], len(location["character_positions"])) == ("LA", 2)


def test_create_location_api(game):
    client = http(game.gm, game.lobby)
    data = {"lobbyId": game.lobby.id, "locationName": "Cave", "locationRowsCount": 7, "locationColumnsCount": 8}
    assert post_json(client, "/battlefield/create_location_api/", data).status_code == 200
    location = Location.objects.get(name="Cave")
    assert (location.lobby, location.rows_count, location.columns_count) == (game.lobby, 7, 8)
    assert post_json(client, "/battlefield/create_location_api/", {**data, "lobbyId": 99999}).status_code == 400


def test_select_location_requires_membership(game):
    assert http(game.stranger, game.lobby, game.location).post("/battlefield/select_location/").status_code == 400


def test_only_gm_adds_users(game):
    data = {"lobbyId": game.lobby.id, "selectedUserId": game.stranger.id}
    assert http(game.player, game.lobby).post("/api/lobby/add_user_to_lobby/", data).status_code == 405
    assert not LobbyMembershipUser.objects.filter(user=game.stranger, lobby=game.lobby).exists()
    assert http(game.gm, game.lobby).post("/api/lobby/add_user_to_lobby/", data).status_code == 200
    assert LobbyMembershipUser.objects.get(user=game.stranger, lobby=game.lobby).role.name == "Player"


def test_member_without_role_is_not_gm(game):
    LobbyMembershipUser.objects.filter(user=game.player).update(role=None)
    client = http(game.player, game.lobby)
    assert client.get("/battlefield/").status_code == 200
    assert client.post("/lobby/add_npc_to_lobby/", {}).status_code == 403


def test_gm_adds_character_by_api(game):
    character = new_character(game.player)
    response = add_character(http(game.gm, game.lobby), character, game.lobby, game.location, 4, 4)
    assert (response.status_code, position(character)) == (200, (4, 4))
    assert character.states.get().current_hit_points == 7


# Fixed: one set of placement rules for every entry point

@pytest.mark.parametrize("row,column,status", [(0, 0, 200), (4, 4, 200), (-1, 0, 400), (5, 0, 400), (0, -1, 400), (0, 5, 400)])
def test_character_is_placed_only_inside_the_map(game, row, column, status):
    character = new_character(game.player)
    assert add_character(http(game.gm, game.lobby), character, game.lobby, game.location, row, column).status_code == status
    form = {"character_id": new_character(game.player, "by form").id, "location_id": game.location.id,
            "target_row": row, "target_column": column}
    assert http(game.gm, game.lobby).post("/lobby/add_character_to_lobby/", form).status_code == status
    placed = 2 if status == 200 else 0
    assert CharacterPosition.objects.filter(character_state__character__character_name__in=["new", "by form"]).count() == placed


def test_location_of_another_lobby_is_refused(game):
    character = new_character(game.stranger)
    response = add_character(http(game.stranger, game.foreign_lobby), character, game.foreign_lobby, game.location)
    assert response.status_code == 400
    assert not character.states.exists()


def test_character_of_non_member_is_refused(game):
    character = new_character(game.stranger)
    assert add_character(http(game.gm, game.lobby), character, game.lobby, game.location).status_code == 400
    assert not character.states.exists()


def test_only_gm_adds_character_by_api(game):
    character = new_character(game.player)
    assert add_character(http(game.player, game.lobby), character, game.lobby, game.location).status_code == 403
    assert add_character(Client(), character, game.lobby, game.location).status_code == 401
    assert not character.states.exists()


def test_character_in_two_locations_of_a_lobby(game):
    second = Location.objects.create(name="LA2", lobby=game.lobby)
    client = http(game.gm, game.lobby)
    assert add_character(client, game.player_character, game.lobby, second).status_code == 200
    assert add_character(client, game.player_character, game.lobby, second).status_code == 400
    assert game.player_character.states.count() == 1
    assert game.player_character.states.get().current_hit_points == 10


# Fixed: characters, skills, spells, import

def test_create_character_keeps_all_values(game):
    client = http(game.player, game.lobby)
    assert client.post("/characters/create_character/", CHARACTER_FORM).url == "/"
    character = Character.objects.get(character_name="Hero")
    assert (character.user, character.level, character.experience, character.is_npc) == (game.player, 5, 700, False)
    assert (character.max_hit_points, character.armor_class, character.movement_speed) == (31, 14, 25)
    assert (character.stats.strength, character.stats.charisma) == (18, 15)
    assert (character.money.gold_coins, character.money.copper_coins) == (3, 0)
    assert (character.entity_base.character_class, character.entity_base.mastery) == ("Wizard", 2)


def test_create_character_page_has_all_required_fields(game):
    html = http(game.player, game.lobby).get("/characters/create_character/").content.decode()
    assert [name for name in CHARACTER_FORM if name != "gold_coins" and f'name="{name}"' not in html] == []


@pytest.mark.parametrize("change", [
    {"entity_base_name": ""}, {"max_hit_points": ""}, {"level": "abc"}, {"level": 0}, {"movement_speed": -1}, {"strength": 10**30},
])
def test_invalid_character_leaves_no_rows(game, change):
    def count():
        return [model.objects.count() for model in (Character, EntityBase, CharacterMoney, CharacterStats)]
    before = count()
    response = http(game.player, game.lobby).post("/characters/create_character/", {**CHARACTER_FORM, **change})
    assert response.url == "/characters/create_character/"
    assert count() == before


def test_unchanged_template_is_reused_and_changed_one_is_copied(game):
    base = EntityBase.objects.create(entity_base_name="Hero", character_class="Wizard", mastery=2)
    client = http(game.player, game.lobby)
    client.post("/characters/create_character/", {**CHARACTER_FORM, "selected_character_base": base.id})
    client.post("/characters/create_character/", {**CHARACTER_FORM, "selected_character_base": base.id, "race": "Elf"})
    first, second = Character.objects.filter(character_name="Hero").order_by("id")
    assert first.entity_base == base
    assert (second.entity_base != base, second.entity_base.race) == (True, "Elf")


def test_create_skill_and_spell(game):
    client = http(game.player, game.lobby)
    common = {"atack_roll": "", "damage_dice": "d6", "damage_dice_count": 2, "damage_modificator": -1,
              "saving_throw": "dex", "required_spell_circle": 3}
    assert client.post("/characters/create_skill/", {**common, "skill_name": "Kick"}).status_code == 302
    assert client.post("/characters/create_spell/", {**common, "spell_name": "Fire"}).status_code == 302
    skill, spell = CharacterSkills.objects.get(), CharacterSpells.objects.get()
    assert (skill.skill_name, skill.damage_dice_count, skill.is_using_spell_circle) == ("Kick", 2, False)
    assert (spell.spell_name, spell.damage_modificator, spell.is_using_spell_circle) == ("Fire", -1, True)
    assert client.post("/characters/create_skill/", {**common, "skill_name": ""}).status_code == 200
    assert CharacterSkills.objects.count() == 1


def upload(client, content):
    return client.post("/characters/upload_json/", {"json_file": SimpleUploadedFile("hero.json", content)})


def test_import_longstory_character(game):
    data = {
        "name": {"value": "Mira"}, "info": {"charClass": {"value": "Bard"}, "level": {"value": 3}, "experience": {"value": ""}},
        "subInfo": {"age": {"value": ""}, "height": {"value": 170}},
        "vitality": {"hp-max": {"value": 24}, "speed": {"value": "35"}, "ac": {"value": 13}},
        "stats": {"cha": {"score": 17}}, "coins": {"gp": {"value": 8}}, "spells": {"slots-2": {"value": 4}},
    }
    response = upload(http(game.player, game.lobby), json.dumps({"data": json.dumps(data)}).encode())
    assert response.url == "/lobby/"
    character = Character.objects.get(character_name="Mira")
    assert (character.user, character.level, character.experience) == (game.player, 3, 0)
    assert (character.max_hit_points, character.movement_speed, character.armor_class) == (24, 35, 13)
    assert (character.stats.charisma, character.stats.strength) == (17, 10)
    assert (character.money.gold_coins, character.spell_circle_slots.circle_2) == (8, 4)
    assert (character.entity_base.character_class, character.entity_base.height) == ("Bard", "170")


@pytest.mark.parametrize("content", [
    b"[]", b"{}", b"not json", b'{"data": 5}', b'{"data": "[]"}', b'{"data": "{}"}', b'{"data": "{\\"name\\": 1}"}', b"[" * 200000,
], ids=range(8))
def test_bad_import_shows_an_error(game, content):
    before = Character.objects.count()
    response = upload(http(game.player, game.lobby), content)
    assert response.status_code == 200
    assert response.context["upload_json_files_form"].errors
    assert Character.objects.count() == before


# Architecture

def test_data_access_stays_in_service_layer():
    root = Path(settings.BASE_DIR)
    files = [root / app / name for app in ("accounts", "battlefield", "characters", "lobby", "location")
             for name in ("views.py", "api.py", "consumers.py")]
    files += [root / "battlefield/utils/decorators.py", root / "core/managers/SessionManager.py"]
    found = [f"{path.relative_to(root)}: {line.strip()}" for path in files if path.exists()
             for line in path.read_text(encoding="utf-8").splitlines()
             if re.search(r"\.objects\.|\.save\(", line) and not line.strip().startswith("#")]
    assert found == []
