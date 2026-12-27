from django.contrib import admin

from .models import (
    EntityBase, Character, CharacterState, CharacterPosition,
    CharacterStats, CharacterMoney, CharacterSpellCircleSlots, Ability
)

# Register your models here.
admin.site.register(CharacterStats)
admin.site.register(CharacterMoney)
admin.site.register(CharacterSpellCircleSlots)
admin.site.register(Ability)
admin.site.register(EntityBase)
admin.site.register(Character)
admin.site.register(CharacterState)
admin.site.register(CharacterPosition)