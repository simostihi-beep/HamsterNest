"""UI string loading. All player-facing text lives in strings/<lang>.json."""

import json
import os

import config

_cache = {}


def load_strings(lang=None):
    """Return the string table for `lang` (default: config.DEFAULT_LANGUAGE)."""
    lang = lang or config.DEFAULT_LANGUAGE
    if lang not in _cache:
        path = os.path.join(config.STRINGS_DIR, lang + ".json")
        with open(path, "r", encoding="utf-8") as handle:
            _cache[lang] = json.load(handle)
    return _cache[lang]


def t(key, lang=None, **params):
    """Translate `key` and fill {placeholders} with `params`."""
    table = load_strings(lang)
    text = table.get(key, key)
    if params:
        try:
            return text.format(**params)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def clear_cache():
    _cache.clear()


def strings_json(lang=None):
    """Return the string table as JSON for the browser."""
    return json.dumps(load_strings(lang), ensure_ascii=False)
