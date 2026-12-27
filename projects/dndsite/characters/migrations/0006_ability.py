from django.db import migrations, models

SOURCES = [("skill", "CharacterSkills", "skill_name"), ("spell", "CharacterSpells", "spell_name")]
SAME_FIELDS = ["damage_dice", "damage_dice_count", "saving_throw", "is_using_spell_circle", "required_spell_circle"]


def join_tables(apps, schema_editor):
    Ability = apps.get_model("characters", "Ability")
    for kind, model_name, name_field in SOURCES:
        for old in apps.get_model("characters", model_name).objects.order_by("id"):
            Ability.objects.create(
                kind=kind, name=getattr(old, name_field), attack_roll=old.atack_roll,
                damage_modifier=old.damage_modificator, **{field: getattr(old, field) for field in SAME_FIELDS},
            )


def split_table(apps, schema_editor):
    Ability = apps.get_model("characters", "Ability")
    for kind, model_name, name_field in SOURCES:
        for new in Ability.objects.filter(kind=kind).order_by("id"):
            apps.get_model("characters", model_name).objects.create(
                atack_roll=new.attack_roll, damage_modificator=new.damage_modifier,
                **{name_field: new.name}, **{field: getattr(new, field) for field in SAME_FIELDS},
            )


class Migration(migrations.Migration):
    """Skills and spells had two tables with the same columns."""
    dependencies = [("characters", "0005_remove_character_current_hit_points_and_more")]

    operations = [
        migrations.CreateModel(
            name="Ability",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("kind", models.CharField(choices=[("skill", "Skill"), ("spell", "Spell")], max_length=5)),
                ("name", models.CharField(max_length=50)),
                ("attack_roll", models.CharField(max_length=10)),
                ("damage_dice", models.CharField(max_length=10)),
                ("damage_dice_count", models.IntegerField(default=1)),
                ("damage_modifier", models.IntegerField(default=0)),
                ("saving_throw", models.CharField(default="dex", max_length=5)),
                ("is_using_spell_circle", models.BooleanField(default=False)),
                ("required_spell_circle", models.IntegerField(default=1)),
            ],
            options={"verbose_name_plural": "abilities"},
        ),
        migrations.RunPython(join_tables, split_table),
        migrations.DeleteModel(name="CharacterSkills"),
        migrations.DeleteModel(name="CharacterSpells"),
    ]
