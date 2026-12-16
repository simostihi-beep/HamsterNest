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
DAILY_BONUS_SEEDS = 25
MAX_PURCHASE_QUANTITY = 10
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
# Shop and cage items
# ---------------------------------------------------------------------------
SHOP_CATEGORIES = ("food", "cage", "toys", "accessories", "care")
# How many placed items of each slot one cage can hold.
CAGE_SLOT_LIMITS = {"bedding": 1, "bed": 1, "wheel": 1, "house": 1, "nest": 1, "toy": 3, "decor": 4}
# Each comfort point from placed items adds this much morale per hour.
COMFORT_MORALE_PER_HOUR = 0.2
# Each placed toy adds this share of extra morale to the play action.
PLAY_TOY_MORALE_BONUS = 0.1
ITEM_POSITION_MIN = 0.0
ITEM_POSITION_MAX = 100.0

# ---------------------------------------------------------------------------
# Items. `kind` is "consumable" (given to a hamster), "placeable" (put in a
# cage, with `slot` and `comfort`) or "wearable" (dress-up, with `slot`).
# `effects` are stat changes (or "affection") applied when the item is given.
# `level` is the player level needed to buy the item.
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
    # Cage
    "soft_bedding": {
        "category": "cage", "kind": "placeable", "slot": "bedding", "price": 15, "level": 1,
        "icon": "bedding", "comfort": 1,
    },
    "cosy_bed": {
        "category": "cage", "kind": "placeable", "slot": "bed", "price": 35, "level": 1,
        "icon": "bed", "comfort": 3,
    },
    "running_wheel": {
        "category": "cage", "kind": "placeable", "slot": "wheel", "price": 45, "level": 1,
        "icon": "wheel", "comfort": 4,
    },
    "wooden_house": {
        "category": "cage", "kind": "placeable", "slot": "house", "price": 55, "level": 2,
        "icon": "house", "comfort": 5,
    },
    "fluffy_nest": {
        "category": "cage", "kind": "placeable", "slot": "nest", "price": 40, "level": 2,
        "icon": "nest", "comfort": 2,
    },
    "little_lamp": {
        "category": "cage", "kind": "placeable", "slot": "decor", "price": 20, "level": 1,
        "icon": "lamp", "comfort": 2,
    },
    "flower_pot": {
        "category": "cage", "kind": "placeable", "slot": "decor", "price": 24, "level": 1,
        "icon": "flowerpot", "comfort": 3,
    },
    "bunting_flags": {
        "category": "cage", "kind": "placeable", "slot": "decor", "price": 30, "level": 2,
        "icon": "bunting", "comfort": 4,
    },
    "star_mobile": {
        "category": "cage", "kind": "placeable", "slot": "decor", "price": 40, "level": 3,
        "icon": "mobile", "comfort": 5,
    },
    # Toys
    "chew_blocks": {
        "category": "toys", "kind": "placeable", "slot": "toy", "price": 18, "level": 1,
        "icon": "blocks", "comfort": 1,
    },
    "ball_toy": {
        "category": "toys", "kind": "placeable", "slot": "toy", "price": 22, "level": 1,
        "icon": "ball", "comfort": 2,
    },
    "tunnel": {
        "category": "toys", "kind": "placeable", "slot": "toy", "price": 26, "level": 1,
        "icon": "tunnel", "comfort": 2,
    },
    "seesaw": {
        "category": "toys", "kind": "placeable", "slot": "toy", "price": 35, "level": 2,
        "icon": "seesaw", "comfort": 3,
    },
    "swing": {
        "category": "toys", "kind": "placeable", "slot": "toy", "price": 50, "level": 3,
        "icon": "swing", "comfort": 4,
    },
    # Accessories
    "bow_tie": {
        "category": "accessories", "kind": "wearable", "slot": "accessory", "price": 30,
        "level": 1, "icon": "bowtie",
    },
    "flower_clip": {
        "category": "accessories", "kind": "wearable", "slot": "accessory", "price": 35,
        "level": 1, "icon": "flowerclip",
    },
    "scarf": {
        "category": "accessories", "kind": "wearable", "slot": "accessory", "price": 50,
        "level": 2, "icon": "scarf",
    },
    "glasses": {
        "category": "accessories", "kind": "wearable", "slot": "accessory", "price": 60,
        "level": 3, "icon": "glasses",
    },
    "straw_hat": {
        "category": "accessories", "kind": "wearable", "slot": "hat", "price": 35,
        "level": 1, "icon": "strawhat",
    },
    "acorn_cap": {
        "category": "accessories", "kind": "wearable", "slot": "hat", "price": 45,
        "level": 2, "icon": "acorncap",
    },
    "crown": {
        "category": "accessories", "kind": "wearable", "slot": "hat", "price": 120,
        "level": 4, "icon": "crown",
    },
}
