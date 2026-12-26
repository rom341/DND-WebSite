from django import forms
from django.forms import ModelForm
from characters.models import EntityBase

MAX_NUMBER = 1_000_000

STATS = ["strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma"]
COINS = ["copper_coins", "silver_coins", "electrum_coins", "gold_coins", "platinum_coins"]

class EntityBaseForm(ModelForm):
    class Meta:
        model = EntityBase
        fields = [
            "entity_base_name",
            "character_class",
            "character_sub_class",
            "race",
            "alignment",
            "size",
            "age",
            "height",
            "weight",
            "mastery",
            ]


class CharacterDetailsForm(forms.Form):
    """Numbers of a character that do not belong to its template."""
    selected_character_base = forms.IntegerField(required=False, max_value=MAX_NUMBER)
    level = forms.IntegerField(min_value=1, max_value=MAX_NUMBER)
    experience_points = forms.IntegerField(min_value=0, max_value=MAX_NUMBER)
    max_hit_points = forms.IntegerField(min_value=0, max_value=MAX_NUMBER)
    armor_class = forms.IntegerField(min_value=0, max_value=MAX_NUMBER)
    movement_speed = forms.IntegerField(min_value=0, max_value=MAX_NUMBER)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in STATS:
            self.fields[name] = forms.IntegerField(min_value=0, max_value=MAX_NUMBER)
        for name in COINS:
            self.fields[name] = forms.IntegerField(required=False, min_value=0, max_value=MAX_NUMBER)

    def get_character_fields(self) -> dict:
        data = self.cleaned_data
        return {
            "level": data["level"],
            "experience": data["experience_points"],
            "max_hit_points": data["max_hit_points"],
            "armor_class": data["armor_class"],
            "movement_speed": data["movement_speed"],
        }

    def get_stats(self) -> dict:
        return {name: self.cleaned_data[name] for name in STATS}

    def get_money(self) -> dict:
        return {name: self.cleaned_data[name] or 0 for name in COINS}
