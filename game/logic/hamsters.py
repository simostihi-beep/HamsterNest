"""Hamster lifecycle: shelter, adoption, time ticks, care actions and state."""

import json
import math
import random

import config
from .. import db, i18n
from . import clock, genetics, stats
from .errors import GameError

SLEEP_COOLDOWN_ACTIONS = ("water", "pet", "play", "clean", "use_item")


def _dumps(value):
    return json.dumps(value, separators=(",", ":"))


def _loads(text):
    if not text:
        return {}
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return {}


# ---------------------------------------------------------------------------
# Row helpers
# ---------------------------------------------------------------------------
def row_to_hamster(row):
    hamster = dict(row)
    hamster["cooldowns"] = _loads(hamster.get("cooldowns"))
    hamster["sick"] = int(hamster.get("sick") or 0)
    hamster["sleeping"] = int(hamster.get("sleeping") or 0)
    return hamster


def row_to_cage(row):
    cage = dict(row)
    cage["cooldowns"] = _loads(cage.get("cooldowns"))
    return cage


def get_hamster(conn, hamster_id):
    row = conn.execute(
        "SELECT * FROM hamsters WHERE id = ? AND cage_id IS NOT NULL", (hamster_id,)
    ).fetchone()
    return row_to_hamster(row) if row is not None else None


def count_owned(conn):
    return conn.execute(
        "SELECT COUNT(*) AS c FROM hamsters WHERE cage_id IS NOT NULL"
    ).fetchone()["c"]


def save_hamster_state(conn, hamster, now):
    conn.execute(
        """UPDATE hamsters SET
               name = ?, hunger = ?, thirst = ?, energy = ?, hygiene = ?, morale = ?,
               health = ?, affection = ?, sick = ?, sleeping = ?, sleep_remaining = ?,
               cooldowns = ?, stage = ?, age_seconds = ?, cage_id = ?, hat = ?,
               accessory = ?, last_update = ?, last_action = ?, last_action_at = ?
           WHERE id = ?""",
        (
            hamster["name"], hamster["hunger"], hamster["thirst"], hamster["energy"],
            hamster["hygiene"], hamster["morale"], hamster["health"], hamster["affection"],
            int(hamster["sick"]), int(hamster["sleeping"]), hamster["sleep_remaining"],
            _dumps(hamster.get("cooldowns") or {}), hamster["stage"], hamster["age_seconds"],
            hamster["cage_id"], hamster.get("hat"), hamster.get("accessory"), now,
            hamster.get("last_action"), hamster.get("last_action_at"), hamster["id"],
        ),
    )


# ---------------------------------------------------------------------------
# Inventory
# ---------------------------------------------------------------------------
def inventory_map(conn):
    result = {}
    for row in conn.execute("SELECT item_id, quantity FROM inventory ORDER BY item_id").fetchall():
        if row["quantity"] > 0 and row["item_id"] in config.ITEMS:
            result[row["item_id"]] = int(row["quantity"])
    return result


def inventory_quantity(conn, item_id):
    row = conn.execute(
        "SELECT quantity FROM inventory WHERE item_id = ?", (item_id,)
    ).fetchone()
    return int(row["quantity"]) if row is not None else 0


def add_item(conn, item_id, quantity):
    if item_id not in config.ITEMS or quantity <= 0:
        return
    conn.execute(
        "INSERT INTO inventory (item_id, quantity) VALUES (?, ?) "
        "ON CONFLICT(item_id) DO UPDATE SET quantity = quantity + excluded.quantity",
        (item_id, int(quantity)),
    )


def take_item(conn, item_id, quantity=1):
    """Remove items from the inventory. Raises GameError when there are too few."""
    cursor = conn.execute(
        "UPDATE inventory SET quantity = quantity - ? WHERE item_id = ? AND quantity >= ?",
        (int(quantity), item_id, int(quantity)),
    )
    if cursor.rowcount == 0:
        raise GameError("no_item", item_id=item_id)


# ---------------------------------------------------------------------------
# Shelter
# ---------------------------------------------------------------------------
def _used_names(conn):
    names = {row["name"] for row in conn.execute("SELECT name FROM shelter").fetchall()}
    names |= {row["name"] for row in conn.execute("SELECT name FROM hamsters").fetchall()}
    return names


def _pick_name(conn, rng):
    used = _used_names(conn)
    choices = [name for name in config.HAMSTER_NAMES if name not in used]
    if not choices:
        choices = list(config.HAMSTER_NAMES)
    return rng.choice(choices)


def random_hamster_fields(conn, rng=None, age_hours=None):
    """Roll a fresh hamster: genes, visible traits, name, sex and personality."""
    rng = rng or random
    coat_gene = genetics.random_genotype("coat", rng)
    pattern_gene = genetics.random_genotype("pattern", rng)
    if age_hours is None:
        age_hours = config.SHELTER_AGE_HOURS
    return {
        "name": _pick_name(conn, rng),
        "sex": rng.choice(config.HAMSTER_SEXES),
        "coat_gene": coat_gene,
        "pattern_gene": pattern_gene,
        "coat": genetics.phenotype("coat", coat_gene),
        "pattern": genetics.phenotype("pattern", pattern_gene),
        "personality": rng.choice(list(config.PERSONALITIES)),
        "age_seconds": float(age_hours) * 3600.0,
    }


def fill_shelter(conn, rng=None, now=None):
    """Make sure every shelter slot holds a hamster."""
    rng = rng or random
    now = clock.real_now() if now is None else now
    filled = {row["slot"] for row in conn.execute("SELECT slot FROM shelter").fetchall()}
    for slot in range(1, config.SHELTER_OFFER_COUNT + 1):
        if slot in filled:
            continue
        fields = random_hamster_fields(conn, rng)
        conn.execute(
            """INSERT INTO shelter
                   (slot, name, sex, coat_gene, pattern_gene, coat, pattern, personality,
                    age_seconds, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                slot, fields["name"], fields["sex"], fields["coat_gene"], fields["pattern_gene"],
                fields["coat"], fields["pattern"], fields["personality"], fields["age_seconds"], now,
            ),
        )


def shelter_offers(conn, now=None):
    owned = count_owned(conn)
    cost = 0 if owned == 0 else config.ADOPTION_COST
    offers = []
    for row in conn.execute("SELECT * FROM shelter ORDER BY slot").fetchall():
        offers.append({
            "slot": row["slot"],
            "name": row["name"],
            "sex": row["sex"],
            "coat_gene": row["coat_gene"],
            "pattern_gene": row["pattern_gene"],
            "coat": row["coat"],
            "pattern": row["pattern"],
            "personality": row["personality"],
            "stage": stats.stage_for_age(row["age_seconds"]),
            "cost": cost,
        })
    return offers


# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------
def bootstrap_game(conn, rng=None, now=None):
    """Create starting settings, cages, inventory and shelter offers once."""
    rng = rng or random
    now = clock.real_now() if now is None else now
    defaults = (
        ("seeds", config.STARTING_SEEDS),
        ("player_level", config.STARTING_LEVEL),
        ("player_xp", 0),
        ("time_scale", config.DEFAULT_TIME_SCALE),
        ("last_tick", float(now)),
    )
    for key, value in defaults:
        if db.get_setting(conn, key) is None:
            db.set_setting(conn, key, value)

    cage_count = conn.execute("SELECT COUNT(*) AS c FROM cages").fetchone()["c"]
    if cage_count == 0:
        for index in range(config.STARTING_CAGES):
            name = config.CAGE_NAMES[index % len(config.CAGE_NAMES)]
            conn.execute(
                "INSERT INTO cages (name, cleanliness, unlocked, cooldowns) VALUES (?, ?, 1, '{}')",
                (name, config.CAGE_CLEANLINESS_START),
            )

    if conn.execute("SELECT COUNT(*) AS c FROM inventory").fetchone()["c"] == 0:
        for item_id, quantity in config.STARTING_INVENTORY.items():
            conn.execute(
                "INSERT INTO inventory (item_id, quantity) VALUES (?, ?)",
                (item_id, int(quantity)),
            )

    fill_shelter(conn, rng, now)
    conn.commit()


# ---------------------------------------------------------------------------
# Time tick
# ---------------------------------------------------------------------------
def tick(conn, now=None):
    """Advance every owned hamster and cage by the elapsed game time.

    The elapsed time is real time multiplied by the developer time scale and
    capped at OFFLINE_CAP_HOURS. Returns the game seconds applied.
    """
    now = clock.real_now() if now is None else now
    last_tick = db.get_number(conn, "last_tick", now)
    real_elapsed = float(now) - last_tick
    if real_elapsed <= 0:
        if real_elapsed < 0:
            db.set_setting(conn, "last_tick", float(now))
            conn.commit()
        return 0.0

    scale = db.get_number(conn, "time_scale", config.DEFAULT_TIME_SCALE)
    dt = min(real_elapsed * max(0.0, scale), config.OFFLINE_CAP_HOURS * 3600.0)

    rows = conn.execute("SELECT * FROM hamsters WHERE cage_id IS NOT NULL").fetchall()
    for row in rows:
        hamster = row_to_hamster(row)
        stats.apply_elapsed(hamster, dt)
        save_hamster_state(conn, hamster, now)

    for row in conn.execute("SELECT * FROM cages").fetchall():
        cage = row_to_cage(row)
        stats.decay_cage(cage, dt)
        conn.execute(
            "UPDATE cages SET cleanliness = ?, cooldowns = ? WHERE id = ?",
            (cage["cleanliness"], _dumps(cage["cooldowns"]), cage["id"]),
        )

    db.set_setting(conn, "last_tick", float(now))
    conn.commit()
    return dt


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------
def public_cage(cage):
    return {
        "id": cage["id"],
        "name": cage["name"],
        "cleanliness": round(float(cage["cleanliness"]), 1),
        "unlocked": bool(cage["unlocked"]),
        "cooldowns": {k: round(v, 1) for k, v in (cage.get("cooldowns") or {}).items() if v > 0},
    }


def public_hamster(hamster):
    return {
        "id": hamster["id"],
        "name": hamster["name"],
        "sex": hamster["sex"],
        "coat": hamster["coat"],
        "coat_gene": hamster["coat_gene"],
        "pattern": hamster["pattern"],
        "pattern_gene": hamster["pattern_gene"],
        "personality": hamster["personality"],
        "stage": hamster["stage"],
        "age_seconds": round(float(hamster["age_seconds"]), 1),
        "stats": {key: round(max(0.0, float(hamster[key])), 1) for key in config.STAT_KEYS},
        "affection": round(float(hamster["affection"]), 1),
        "sick": bool(hamster["sick"]),
        "sleeping": bool(hamster["sleeping"]),
        "sleep_remaining": round(float(hamster["sleep_remaining"]), 1),
        "cooldowns": {k: round(v, 1) for k, v in hamster["cooldowns"].items() if v > 0},
        "hat": hamster.get("hat"),
        "accessory": hamster.get("accessory"),
        "cage_id": hamster["cage_id"],
    }


def public_items():
    result = {}
    for item_id, spec in config.ITEMS.items():
        data = dict(spec)
        data["id"] = item_id
        data["effects"] = dict(spec.get("effects", {}))
        data["name"] = i18n.t("item." + item_id + ".name")
        data["desc"] = i18n.t("item." + item_id + ".desc")
        result[item_id] = data
    return result


def player_info(conn):
    owned = count_owned(conn)
    cages = [
        public_cage(row_to_cage(row))
        for row in conn.execute("SELECT * FROM cages ORDER BY id").fetchall()
    ]
    capacity = sum(config.CAGE_CAPACITY for cage in cages if cage["unlocked"])
    level = db.get_int(conn, "player_level", config.STARTING_LEVEL)
    return {
        "seeds": db.get_int(conn, "seeds", config.STARTING_SEEDS),
        "level": level,
        "xp": db.get_int(conn, "player_xp", 0),
        "xp_next": config.xp_for_level(level),
        "time_scale": db.get_int(conn, "time_scale", config.DEFAULT_TIME_SCALE),
        "time_scale_options": list(config.TIME_SCALE_OPTIONS),
        "dev_mode": bool(config.DEV_MODE),
        "offline_cap_hours": config.OFFLINE_CAP_HOURS,
        "owned_count": owned,
        "capacity": capacity,
        "space_left": max(0, capacity - owned),
        "next_adoption_cost": 0 if owned == 0 else config.ADOPTION_COST,
        "cages": cages,
    }


def get_state(conn, now=None):
    """Run the clock and return everything the browser needs to draw the game."""
    tick(conn, now)
    hamsters = [
        public_hamster(row_to_hamster(row))
        for row in conn.execute(
            "SELECT * FROM hamsters WHERE cage_id IS NOT NULL ORDER BY id"
        ).fetchall()
    ]
    return {
        "player": player_info(conn),
        "hamsters": hamsters,
        "shelter": shelter_offers(conn),
        "inventory": inventory_map(conn),
        "items": public_items(),
    }


# ---------------------------------------------------------------------------
# Adoption
# ---------------------------------------------------------------------------
def _find_cage_with_space(conn):
    row = conn.execute(
        """SELECT c.* FROM cages c
           WHERE c.unlocked = 1
             AND (SELECT COUNT(*) FROM hamsters h WHERE h.cage_id = c.id) < ?
           ORDER BY c.id LIMIT 1""",
        (config.CAGE_CAPACITY,),
    ).fetchone()
    return row_to_cage(row) if row is not None else None


def adopt(conn, slot, now=None, rng=None):
    """Adopt the hamster in shelter `slot`. The first adoption is free."""
    rng = rng or random
    now = clock.real_now() if now is None else now
    tick(conn, now)

    try:
        slot = int(slot)
    except (TypeError, ValueError):
        raise GameError("shelter_empty")

    row = conn.execute("SELECT * FROM shelter WHERE slot = ?", (slot,)).fetchone()
    if row is None:
        raise GameError("shelter_empty")

    owned = count_owned(conn)
    cost = 0 if owned == 0 else config.ADOPTION_COST
    seeds = db.get_int(conn, "seeds", config.STARTING_SEEDS)
    if seeds < cost:
        raise GameError("not_enough_seeds", needed=cost, seeds=seeds)

    cage = _find_cage_with_space(conn)
    if cage is None:
        raise GameError("no_space")

    start = config.ADOPT_START_STATS
    cursor = conn.execute(
        """INSERT INTO hamsters
               (name, sex, coat_gene, pattern_gene, coat, pattern, personality, stage,
                age_seconds, hunger, thirst, energy, hygiene, morale, health, affection,
                sick, sleeping, sleep_remaining, cooldowns, cage_id, adopted_at, last_update)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, '{}', ?, ?, ?)""",
        (
            row["name"], row["sex"], row["coat_gene"], row["pattern_gene"], row["coat"],
            row["pattern"], row["personality"], stats.stage_for_age(row["age_seconds"]),
            float(row["age_seconds"]), float(start["hunger"]), float(start["thirst"]),
            float(start["energy"]), float(start["hygiene"]), float(start["morale"]),
            float(start["health"]), float(config.ADOPT_START_AFFECTION), cage["id"],
            float(now), float(now),
        ),
    )
    hamster_id = cursor.lastrowid

    if cost > 0:
        seeds -= cost
        db.set_setting(conn, "seeds", seeds)

    conn.execute("DELETE FROM shelter WHERE slot = ?", (slot,))
    fill_shelter(conn, rng, now)
    conn.commit()

    hamster = get_hamster(conn, hamster_id)
    return {"hamster": public_hamster(hamster), "cost": cost, "seeds": seeds}


# ---------------------------------------------------------------------------
# Care actions
# ---------------------------------------------------------------------------
def _check_cooldown(cooldowns, action):
    remaining = float(cooldowns.get(action, 0.0) or 0.0)
    if remaining > 0:
        raise GameError("cooldown", seconds=int(math.ceil(remaining)), action=action)


def _finish_care(conn, hamster, now, action, animation, message):
    hamster["last_action"] = action
    hamster["last_action_at"] = float(now)
    for key in config.STAT_KEYS:
        low = config.HEALTH_MIN if key == "health" else config.STAT_MIN
        hamster[key] = stats.clamp(float(hamster[key]), low, config.STAT_MAX)
    hamster["affection"] = stats.clamp(float(hamster["affection"]), 0.0, config.AFFECTION_MAX)
    save_hamster_state(conn, hamster, now)
    conn.commit()
    return {"hamster": public_hamster(hamster), "animation": animation, "message": message}


def _use_item(conn, hamster, item_id, mods):
    item = config.ITEMS.get(item_id)
    if item is None or item.get("kind") != "consumable":
        raise GameError("no_item", item_id=item_id)
    if inventory_quantity(conn, item_id) < 1:
        raise GameError("no_item", item_id=item_id)

    cures = bool(item.get("cures"))
    if cures and not hamster["sick"]:
        raise GameError("not_sick", name=hamster["name"])

    take_item(conn, item_id, 1)

    if cures:
        hamster["sick"] = 0
        hamster["health"] = max(
            float(hamster["health"]) + config.MEDICINE_HEALTH_BONUS,
            config.MEDICINE_HEALTH_FLOOR,
        )

    for key, value in item.get("effects", {}).items():
        if key == "affection":
            hamster["affection"] = float(hamster["affection"]) + float(value) * mods.get("affection_gain", 1.0)
        elif key in config.STAT_KEYS:
            low = config.HEALTH_MIN if key == "health" else config.STAT_MIN
            hamster[key] = stats.clamp(float(hamster[key]) + float(value), low, config.STAT_MAX)

    name = hamster["name"]
    if item.get("category") == "food":
        hamster["affection"] = float(hamster["affection"]) + config.FEED_AFFECTION * mods.get("affection_gain", 1.0)
        return "eating", i18n.t("care.success.feed", name=name)
    if cures:
        return "happy", i18n.t("care.success.medicine", name=name)
    return "happy", i18n.t("care.success.item", name=name, item=i18n.t("item." + item_id + ".name"))


def care(conn, hamster_id, action, item_id=None, now=None):
    """Apply one care action to an owned hamster."""
    now = clock.real_now() if now is None else now
    tick(conn, now)

    hamster = get_hamster(conn, hamster_id)
    if hamster is None:
        raise GameError("hamster_not_found")
    mods = stats.personality_mods(hamster["personality"])
    name = hamster["name"]
    cooldowns = hamster["cooldowns"]

    if action == "sleep":
        if hamster["sleeping"]:
            raise GameError("already_asleep", name=name)
        hamster["sleeping"] = 1
        hamster["sleep_remaining"] = config.SLEEP_DURATION_HOURS * 3600.0
        return _finish_care(
            conn, hamster, now, "sleep", "sleeping", i18n.t("care.success.sleep", name=name)
        )

    if action not in ("use_item", "water", "pet", "play", "clean"):
        raise GameError("unknown_action")

    if hamster["sleeping"]:
        raise GameError("asleep", name=name)

    if action == "use_item":
        animation, message = _use_item(conn, hamster, item_id, mods)
        return _finish_care(conn, hamster, now, action, animation, message)

    if action == "water":
        _check_cooldown(cooldowns, "water")
        hamster["thirst"] = min(config.STAT_MAX, float(hamster["thirst"]) + config.WATER_RESTORE)
        cooldowns["water"] = config.CARE_COOLDOWNS["water"]
        return _finish_care(
            conn, hamster, now, "water", "happy", i18n.t("care.success.water", name=name)
        )

    if action == "pet":
        _check_cooldown(cooldowns, "pet")
        hamster["morale"] = min(config.STAT_MAX, float(hamster["morale"]) + config.PET_MORALE)
        hamster["affection"] = float(hamster["affection"]) + config.PET_AFFECTION * mods.get("affection_gain", 1.0)
        cooldowns["pet"] = config.CARE_COOLDOWNS["pet"]
        return _finish_care(
            conn, hamster, now, "pet", "happy", i18n.t("care.success.pet", name=name)
        )

    if action == "play":
        _check_cooldown(cooldowns, "play")
        if float(hamster["energy"]) < config.PLAY_MIN_ENERGY:
            raise GameError("too_tired", name=name)
        hamster["energy"] = float(hamster["energy"]) - config.PLAY_ENERGY_COST
        hamster["morale"] = float(hamster["morale"]) + config.PLAY_MORALE * mods.get("play_morale", 1.0)
        hamster["affection"] = float(hamster["affection"]) + config.PLAY_AFFECTION * mods.get("affection_gain", 1.0)
        hamster["hygiene"] = float(hamster["hygiene"]) - config.PLAY_HYGIENE_COST
        cooldowns["play"] = config.CARE_COOLDOWNS["play"]
        return _finish_care(
            conn, hamster, now, "play", "playing", i18n.t("care.success.play", name=name)
        )

    # action == "clean": shared cage cooldown
    cage_row = conn.execute("SELECT * FROM cages WHERE id = ?", (hamster["cage_id"],)).fetchone()
    cage = row_to_cage(cage_row)
    _check_cooldown(cage["cooldowns"], "clean")
    cage["cleanliness"] = config.CAGE_CLEANLINESS_START
    cage["cooldowns"]["clean"] = config.CARE_COOLDOWNS["clean"]
    conn.execute(
        "UPDATE cages SET cleanliness = ?, cooldowns = ? WHERE id = ?",
        (cage["cleanliness"], _dumps(cage["cooldowns"]), cage["id"]),
    )
    hamster["hygiene"] = min(config.STAT_MAX, float(hamster["hygiene"]) + config.CLEAN_HYGIENE_RESTORE)
    hamster["morale"] = min(config.STAT_MAX, float(hamster["morale"]) + config.CLEAN_MORALE_BONUS)
    return _finish_care(
        conn, hamster, now, "clean", "happy", i18n.t("care.success.clean", name=name)
    )


# ---------------------------------------------------------------------------
# Rename and developer settings
# ---------------------------------------------------------------------------
def rename(conn, hamster_id, new_name):
    hamster = get_hamster(conn, hamster_id)
    if hamster is None:
        raise GameError("hamster_not_found")
    name = (new_name or "").strip() if isinstance(new_name, str) else ""
    if not name or len(name) > config.MAX_NAME_LENGTH:
        raise GameError("invalid_name", max=config.MAX_NAME_LENGTH)
    hamster["name"] = name
    conn.execute("UPDATE hamsters SET name = ? WHERE id = ?", (name, hamster_id))
    conn.commit()
    return {"hamster": public_hamster(hamster)}


def set_time_scale(conn, scale, now=None):
    """Developer setting: multiply game time for testing."""
    now = clock.real_now() if now is None else now
    if not config.DEV_MODE:
        raise GameError("dev_disabled")
    tick(conn, now)
    try:
        value = int(scale)
    except (TypeError, ValueError):
        raise GameError("invalid_scale")
    if value not in config.TIME_SCALE_OPTIONS or float(value) != float(scale):
        raise GameError("invalid_scale")
    db.set_setting(conn, "time_scale", value)
    conn.commit()
    return value
