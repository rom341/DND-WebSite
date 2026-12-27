"""Skills and spells share one table since migration 0006."""
import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from tests.test_game_access import game, http  # noqa: F401 (game is a fixture)

BEFORE = [("characters", "0005_remove_character_current_hit_points_and_more")]
AFTER = [("characters", "0006_ability")]


def migrate(target):
    executor = MigrationExecutor(connection)
    executor.migrate(target)
    return MigrationExecutor(connection).loader.project_state(target).apps


@pytest.mark.django_db(transaction=True)
def test_migration_keeps_skills_and_spells_both_ways():
    try:
        apps = migrate(BEFORE)
        common = {"atack_roll": "str", "damage_dice": "d6", "damage_dice_count": 2, "damage_modificator": -1,
                  "saving_throw": "con", "required_spell_circle": 3}
        apps.get_model("characters", "CharacterSkills").objects.create(skill_name="Kick", is_using_spell_circle=False, **common)
        apps.get_model("characters", "CharacterSpells").objects.create(spell_name="Fire", is_using_spell_circle=True, **common)

        apps = migrate(AFTER)
        fields = ("kind", "name", "attack_roll", "damage_dice", "damage_dice_count", "damage_modifier", "saving_throw",
                  "is_using_spell_circle", "required_spell_circle")
        assert list(apps.get_model("characters", "Ability").objects.order_by("id").values_list(*fields)) == [
            ("skill", "Kick", "str", "d6", 2, -1, "con", False, 3), ("spell", "Fire", "str", "d6", 2, -1, "con", True, 3)]

        apps = migrate(BEFORE)
        assert apps.get_model("characters", "CharacterSkills").objects.get().skill_name == "Kick"
        assert apps.get_model("characters", "CharacterSpells").objects.get().damage_modificator == -1
    finally:
        migrate(AFTER)


@pytest.mark.django_db
def test_both_pages_share_a_form(game):
    client = http(game.player, game.lobby)
    skill, spell = (client.get(f"/characters/create_{kind}/").content.decode() for kind in ("skill", "spell"))
    assert "Create Skill" in skill and "Create Spell" in spell
    assert "is_using_spell_circle" in skill and "is_using_spell_circle" not in spell
    response = client.post("/characters/create_spell/", {"name": "", "damage_dice": "d8"})
    assert "This field is required" in response.content.decode() and 'value="d8"' in response.content.decode()
