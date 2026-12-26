import json

from service.errors import GameRuleError

MAX_NUMBER = 1_000_000_000


def parse_longstory_character(file_content: str) -> dict:
    """Read a Long Story Short export: arguments of character_services.create_player_character."""
    try:
        data = json.loads(json.loads(file_content)['data'])
    except (ValueError, TypeError, KeyError, RecursionError):
        raise GameRuleError("This is not a Long Story Short character file.") from None

    name = _text(data, 'name', 'value')
    if not name:
        raise GameRuleError("The character in the file has no name.")

    return {
        'entity_base_fields': {
            'entity_base_name': name,
            'character_class': _text(data, 'info', 'charClass', 'value'),
            'character_sub_class': _text(data, 'info', 'charSubclass', 'value'),
            'race': _text(data, 'info', 'race', 'value'),
            'alignment': _text(data, 'info', 'alignment', 'value'),
            'size': _text(data, 'info', 'size', 'value'),
            'age': _number(data, 'subInfo', 'age', 'value', default=0),
            'height': _text(data, 'subInfo', 'height', 'value'),
            'weight': _text(data, 'subInfo', 'weight', 'value'),
        },
        'character_fields': {
            'level': _number(data, 'info', 'level', 'value', default=1),
            'experience': _number(data, 'info', 'experience', 'value', default=0),
            'max_hit_points': _number(data, 'vitality', 'hp-max', 'value', default=0),
            'movement_speed': _number(data, 'vitality', 'speed', 'value', default=30),
            'armor_class': _number(data, 'vitality', 'ac', 'value', default=10),
        },
        'stats': {
            'strength': _number(data, 'stats', 'str', 'score', default=10),
            'dexterity': _number(data, 'stats', 'dex', 'score', default=10),
            'constitution': _number(data, 'stats', 'con', 'score', default=10),
            'intelligence': _number(data, 'stats', 'int', 'score', default=10),
            'wisdom': _number(data, 'stats', 'wis', 'score', default=10),
            'charisma': _number(data, 'stats', 'cha', 'score', default=10),
        },
        'money': {
            'copper_coins': _number(data, 'coins', 'cp', 'value', default=0),
            'silver_coins': _number(data, 'coins', 'sp', 'value', default=0),
            'electrum_coins': _number(data, 'coins', 'ep', 'value', default=0),
            'gold_coins': _number(data, 'coins', 'gp', 'value', default=0),
            'platinum_coins': _number(data, 'coins', 'pp', 'value', default=0),
        },
        'spell_circle_slots': {
            f'circle_{circle}': _number(data, 'spells', f'slots-{circle}', 'value', default=0)
            for circle in range(1, 10)
        },
    }


def _value(data, *path):
    for key in path:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


def _text(data, *path) -> str | None:
    value = _value(data, *path)
    return None if value is None or isinstance(value, (dict, list)) else str(value).strip()


def _number(data, *path, default: int) -> int:
    try:
        number = int(_value(data, *path))
    except (ValueError, TypeError, OverflowError):
        return default
    return number if abs(number) <= MAX_NUMBER else default
