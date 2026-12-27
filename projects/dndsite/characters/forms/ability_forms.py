from django.forms import ModelForm

from characters.models import Ability


class AbilityForm(ModelForm):
    class Meta:
        model = Ability
        fields = [
            "name", "attack_roll", "damage_dice", "damage_dice_count", "damage_modifier", "saving_throw",
            "is_using_spell_circle", "required_spell_circle",
        ]

    def __init__(self, *args, kind: str, **kwargs):
        super().__init__(*args, **kwargs)
        if kind == Ability.Kind.SPELL:
            del self.fields["is_using_spell_circle"]  # a spell always uses a circle
        for name in ("attack_roll", "damage_dice", "saving_throw"):
            self.fields[name].required = False
