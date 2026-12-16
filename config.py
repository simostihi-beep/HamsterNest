"""HamsterNest game rules and balance values.

Every tunable number lives in this file. Logic reads these values at call
time, so tests can patch them safely.
"""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STRINGS_DIR = os.path.join(BASE_DIR, "strings")
DEFAULT_DATABASE = os.path.join(BASE_DIR, "instance", "hamsternest.db")
DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = ("en",)

# ---------------------------------------------------------------------------
# Time
# ---------------------------------------------------------------------------
OFFLINE_CAP_HOURS = 48.0
DEFAULT_TIME_SCALE = 1
TIME_SCALE_OPTIONS = (1, 10, 60, 600)
DEV_MODE = True

# Local web server. app.py uses PORT from the environment, or picks the first
# free port from this list.
HOST = "127.0.0.1"
PORT_CANDIDATES = (5000, 5001, 5050, 8080, 8765)

# ---------------------------------------------------------------------------
# Economy
# ---------------------------------------------------------------------------
STARTING_SEEDS = 120
ADOPTION_COST = 60
STARTING_INVENTORY = {
    "sunflower_seeds": 4,
    "carrot_crunch": 2,
    "medicine": 1,
}

# ---------------------------------------------------------------------------
# Player progression
# ---------------------------------------------------------------------------
STARTING_LEVEL = 1
MAX_LEVEL = 10
LEVEL_XP_BASE = 100
LEVEL_XP_STEP = 50


def xp_for_level(level):
    """Return the XP needed to move from `level` to `level + 1`."""
    return LEVEL_XP_BASE + (level - 1) * LEVEL_XP_STEP


# ---------------------------------------------------------------------------
# Stats (0-100)
# ---------------------------------------------------------------------------
STAT_KEYS = ("hunger", "thirst", "energy", "hygiene", "morale", "health")
STAT_MIN = 0.0
STAT_MAX = 100.0
HEALTH_MIN = 0.0

# Decay per hour while the hamster is awake.
DECAY_PER_HOUR = {
    "hunger": 5.0,
    "thirst": 6.0,
    "energy": 4.0,
    "hygiene": 3.0,
    "morale": 3.0,
}

# Sleep: the hamster sleeps for a few hours and wakes up on its own.
SLEEP_DURATION_HOURS = 3.0
SLEEP_ENERGY_PER_HOUR = 20.0
SLEEP_DECAY_PER_HOUR = {"hunger": 2.0, "thirst": 3.0, "hygiene": 1.0}
SLEEP_MORALE_PER_HOUR = 1.0

# Health and sickness. Hamsters can get sick but never die.
HEALTH_DECAY_PER_CRITICAL_HOUR = 4.0
HEALTH_DECAY_LOW_MORALE_HOUR = 1.5
HEALTH_DECAY_SICK_HOUR = 5.0
HEALTH_RECOVERY_PER_HOUR = 2.0
HEALTH_RECOVERY_MIN = {"hunger": 50.0, "thirst": 50.0, "hygiene": 40.0, "morale": 30.0}
SICK_MORALE_EXTRA_PER_HOUR = 2.0
SICK_ENERGY_EXTRA_PER_HOUR = 1.0
SICK_THRESHOLD = 20.0

# ---------------------------------------------------------------------------
# Cages
# ---------------------------------------------------------------------------
STARTING_CAGES = 1
CAGE_CAPACITY = 2
CAGE_NAMES = ("Cosy Corner", "Sunny Nook", "Clover Den", "Willow Hollow")
CAGE_CLEANLINESS_START = 100.0
CAGE_CLEANLINESS_DECAY_PER_HOUR = 2.5
CLEANLINESS_FOR_BREEDING = 70.0

# ---------------------------------------------------------------------------
# Hamsters, shelter and adoption
# ---------------------------------------------------------------------------
HAMSTER_SEXES = ("male", "female")
MAX_NAME_LENGTH = 16
SHELTER_OFFER_COUNT = 3
SHELTER_AGE_HOURS = 72.0
ADOPT_START_STATS = {
    "hunger": 75.0,
    "thirst": 75.0,
    "energy": 80.0,
    "hygiene": 85.0,
    "morale": 80.0,
    "health": 90.0,
}
ADOPT_START_AFFECTION = 10.0
AFFECTION_MAX = 100.0
HAMSTER_NAMES = (
    "Biscuit", "Nugget", "Pip", "Mochi", "Peanut", "Waffle", "Clover", "Bean",
    "Pumpkin", "Hazel", "Acorn", "Dumpling", "Noodle", "Pebble", "Sprout",
    "Tofu", "Custard", "Maple", "Poppy", "Rolo", "Sesame", "Tater", "Juniper",
    "Pickle", "Muffin", "Olive", "Bramble", "Chestnut", "Doodle", "Fudge",
    "Gizmo", "Honey", "Kiwi", "Latte", "Marble", "Oatmeal", "Pudding",
    "Raisin", "Sundae", "Truffle", "Walnut", "Yuzu", "Ziggy",
)

# Growth: one stage per GROWTH_STAGE_HOURS hours of life.
GROWTH_STAGES = ("baby", "young", "adult")
GROWTH_STAGE_HOURS = 24.0

# Personalities add small stat modifiers. Every value defaults to 1.0.
PERSONALITIES = {
    "foodie": {"mods": {"hunger_decay": 0.85}},
    "sleepy": {"mods": {"energy_decay": 0.85, "sleep_recovery": 1.15}},
    "playful": {"mods": {"morale_decay": 0.85, "play_morale": 1.2}},
    "cleanly": {"mods": {"hygiene_decay": 0.8}},
    "cuddly": {"mods": {"affection_gain": 1.3}},
    "chill": {"mods": {"thirst_decay": 0.85, "health_recovery": 1.15}},
    "brave": {"mods": {"health_decay": 0.85}},
    "curious": {"mods": {"play_morale": 1.25}},
}

# ---------------------------------------------------------------------------
# Care actions
# ---------------------------------------------------------------------------
# Cooldowns in game seconds (they run faster with the developer time scale).
CARE_COOLDOWNS = {"water": 600.0, "pet": 300.0, "play": 900.0, "clean": 1800.0}
WATER_RESTORE = 70.0
PET_MORALE = 12.0
PET_AFFECTION = 3.0
PLAY_MIN_ENERGY = 15.0
PLAY_ENERGY_COST = 15.0
PLAY_MORALE = 18.0
PLAY_AFFECTION = 4.0
PLAY_HYGIENE_COST = 4.0
CLEAN_HYGIENE_RESTORE = 45.0
CLEAN_MORALE_BONUS = 3.0
FEED_AFFECTION = 1.0
MEDICINE_HEALTH_BONUS = 30.0
MEDICINE_HEALTH_FLOOR = 45.0

# ---------------------------------------------------------------------------
# Genetics: two independent loci with simple dominance order.
# The first allele in each list is the most dominant.
# ---------------------------------------------------------------------------
GENETICS = {
    "coat": {
        "alleles": ("G", "C", "S", "R"),
        "phenotypes": {"G": "golden", "C": "cinnamon", "S": "sable", "R": "cream"},
    },
    "pattern": {
        "alleles": ("p", "b", "s", "m"),
        "phenotypes": {"p": "plain", "b": "banded", "s": "spotted", "m": "mottled"},
    },
}

# ---------------------------------------------------------------------------
# Items. `kind` is "consumable" for items used on a hamster.
# `effects` are stat changes (or "affection") applied when the item is given.
# ---------------------------------------------------------------------------
ITEMS = {
    # Food
    "sunflower_seeds": {
        "category": "food", "kind": "consumable", "price": 5, "level": 1, "icon": "sunflower",
        "effects": {"hunger": 15.0, "morale": 2.0, "affection": 0.0},
    },
    "carrot_crunch": {
        "category": "food", "kind": "consumable", "price": 9, "level": 1, "icon": "carrot",
        "effects": {"hunger": 26.0, "morale": 3.0, "affection": 1.0},
    },
    "nut_mix": {
        "category": "food", "kind": "consumable", "price": 15, "level": 2, "icon": "nut",
        "effects": {"hunger": 42.0, "morale": 5.0, "affection": 2.0, "health": 2.0},
    },
    "honey_stick": {
        "category": "food", "kind": "consumable", "price": 22, "level": 3, "icon": "honey",
        "effects": {"hunger": 30.0, "morale": 14.0, "affection": 5.0},
    },
    # Care
    "herbal_bath": {
        "category": "care", "kind": "consumable", "price": 12, "level": 1, "icon": "bath",
        "effects": {"hygiene": 35.0, "morale": 3.0},
    },
    "vitamin_drop": {
        "category": "care", "kind": "consumable", "price": 16, "level": 2, "icon": "vitamin",
        "effects": {"health": 12.0, "energy": 12.0},
    },
    "medicine": {
        "category": "care", "kind": "consumable", "price": 25, "level": 1, "icon": "medicine",
        "cures": True, "effects": {},
    },
}
