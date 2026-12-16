"""Stat decay, sleep, health and sickness simulation.

All functions are pure: they work on plain dictionaries so they are easy to
test without a database.
"""

import config


def clamp(value, low=0.0, high=100.0):
    return max(low, min(high, value))


def personality_mods(personality):
    """Return the modifier dict for a personality (empty if unknown)."""
    spec = config.PERSONALITIES.get(personality or "")
    if not spec:
        return {}
    return dict(spec.get("mods", {}))


def stage_for_age(age_seconds):
    """Return the growth stage for an age in seconds."""
    hours = max(0.0, float(age_seconds)) / 3600.0
    index = int(hours // config.GROWTH_STAGE_HOURS)
    return config.GROWTH_STAGES[min(index, len(config.GROWTH_STAGES) - 1)]


def apply_elapsed(hamster, dt_seconds, comfort=0.0):
    """Advance `hamster` (a dict) by `dt_seconds` of game time.

    Updates stats, sleep state, sickness, cooldowns, age and stage in place.
    `comfort` is the total comfort of the cage items and adds morale over time.
    The step is capped at OFFLINE_CAP_HOURS. Returns the same dict.
    """
    dt = float(dt_seconds)
    if dt <= 0:
        return hamster
    dt = min(dt, config.OFFLINE_CAP_HOURS * 3600.0)
    mods = personality_mods(hamster.get("personality"))

    for key in config.STAT_KEYS:
        hamster[key] = float(hamster.get(key, config.STAT_MAX))

    sleeping = bool(hamster.get("sleeping", 0))
    sleep_remaining = float(hamster.get("sleep_remaining", 0.0) or 0.0)
    awake_dt = dt

    if sleeping:
        sleep_dt = min(dt, max(0.0, sleep_remaining))
        awake_dt = dt - sleep_dt
        hours_sleep = sleep_dt / 3600.0
        if hours_sleep > 0:
            hamster["energy"] += (
                config.SLEEP_ENERGY_PER_HOUR * mods.get("sleep_recovery", 1.0) * hours_sleep
            )
            hamster["morale"] += config.SLEEP_MORALE_PER_HOUR * hours_sleep
            for key, rate in config.SLEEP_DECAY_PER_HOUR.items():
                hamster[key] -= rate * mods.get(key + "_decay", 1.0) * hours_sleep
            sleep_remaining -= sleep_dt
        if sleep_remaining <= 1e-9:
            sleeping = False
            sleep_remaining = 0.0

    if awake_dt > 0:
        hours_awake = awake_dt / 3600.0
        for key, rate in config.DECAY_PER_HOUR.items():
            hamster[key] -= rate * mods.get(key + "_decay", 1.0) * hours_awake

    if comfort and float(comfort) > 0:
        hamster["morale"] += float(comfort) * config.COMFORT_MORALE_PER_HOUR * (dt / 3600.0)

    hamster["sleeping"] = 1 if sleeping else 0
    hamster["sleep_remaining"] = max(0.0, sleep_remaining)

    for key in ("hunger", "thirst", "energy", "hygiene", "morale"):
        hamster[key] = clamp(hamster[key], config.STAT_MIN, config.STAT_MAX)

    sick = bool(hamster.get("sick", 0))
    hours = dt / 3600.0
    criticals = sum(1 for key in ("hunger", "thirst", "hygiene") if hamster[key] <= 0.0)

    health_delta = 0.0
    if criticals:
        health_delta -= (
            criticals * config.HEALTH_DECAY_PER_CRITICAL_HOUR * mods.get("health_decay", 1.0) * hours
        )
    if hamster["morale"] <= 0.0:
        health_delta -= config.HEALTH_DECAY_LOW_MORALE_HOUR * hours

    if sick:
        health_delta -= config.HEALTH_DECAY_SICK_HOUR * hours
        hamster["morale"] = clamp(
            hamster["morale"] - config.SICK_MORALE_EXTRA_PER_HOUR * hours,
            config.STAT_MIN,
            config.STAT_MAX,
        )
        hamster["energy"] = clamp(
            hamster["energy"] - config.SICK_ENERGY_EXTRA_PER_HOUR * hours,
            config.STAT_MIN,
            config.STAT_MAX,
        )
    elif health_delta == 0.0 and all(
        hamster[key] >= value for key, value in config.HEALTH_RECOVERY_MIN.items()
    ):
        health_delta += config.HEALTH_RECOVERY_PER_HOUR * mods.get("health_recovery", 1.0) * hours

    hamster["health"] = clamp(hamster["health"] + health_delta, config.HEALTH_MIN, config.STAT_MAX)
    if not sick and hamster["health"] <= config.SICK_THRESHOLD:
        hamster["sick"] = 1
    else:
        hamster["sick"] = 1 if sick else 0

    if hamster.get("owned", True) and "age_seconds" in hamster:
        hamster["age_seconds"] = float(hamster.get("age_seconds", 0.0)) + dt
        hamster["stage"] = stage_for_age(hamster["age_seconds"])

    cooldowns = {}
    for action, remaining in (hamster.get("cooldowns") or {}).items():
        remaining = float(remaining) - dt
        if remaining > 0:
            cooldowns[action] = remaining
    hamster["cooldowns"] = cooldowns
    return hamster


def decay_cage(cage, dt_seconds):
    """Advance cage cleanliness and cooldowns. `cage` is a dict."""
    dt = max(0.0, float(dt_seconds))
    if dt <= 0:
        return cage
    cage["cleanliness"] = clamp(
        float(cage.get("cleanliness", 100.0)) - config.CAGE_CLEANLINESS_DECAY_PER_HOUR * dt / 3600.0,
        0.0,
        100.0,
    )
    cooldowns = {}
    for action, remaining in (cage.get("cooldowns") or {}).items():
        remaining = float(remaining) - dt
        if remaining > 0:
            cooldowns[action] = remaining
    cage["cooldowns"] = cooldowns
    return cage
