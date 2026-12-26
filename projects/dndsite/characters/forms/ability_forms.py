from django.forms import ModelForm

from characters.models import CharacterSkills, CharacterSpells

COMMON_FIELDS = [
    "atack_roll", "damage_dice", "damage_dice_count", "damage_modificator", "saving_throw", "required_spell_circle",
]


class AbilityForm(ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("atack_roll", "damage_dice", "saving_throw"):
            self.fields[name].required = False


class SkillForm(AbilityForm):
    class Meta:
        model = CharacterSkills
        fields = ["skill_name", "is_using_spell_circle", *COMMON_FIELDS]


class SpellForm(AbilityForm):
    class Meta:
        model = CharacterSpells
        fields = ["spell_name", *COMMON_FIELDS]
