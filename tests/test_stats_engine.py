"""Tests for the pure stat simulation (decay, sleep, health, sickness, growth)."""

import config
from game.logic import stats

HOUR = 3600.0


def make_hamster(**overrides):
    hamster = {
        "personality": "curious",  # no decay modifiers
        "hunger": 100.0,
        "thirst": 100.0,
        "energy": 100.0,
        "hygiene": 100.0,
        "morale": 100.0,
        "health": 100.0,
        "sick": 0,
        "sleeping": 0,
        "sleep_remaining": 0.0,
        "owned": False,
        "cooldowns": {},
    }
    hamster.update(overrides)
    return hamster


def test_awake_decay_for_one_hour():
    hamster = stats.apply_elapsed(make_hamster(), HOUR)
    assert hamster["hunger"] == 95.0
    assert hamster["thirst"] == 94.0
    assert hamster["energy"] == 96.0
    assert hamster["hygiene"] == 97.0
    assert hamster["morale"] == 97.0
    assert hamster["health"] == 100.0
    assert hamster["sick"] == 0


def test_personality_modifier_changes_decay():
    hamster = stats.apply_elapsed(make_hamster(personality="foodie"), HOUR)
    assert hamster["hunger"] == 100.0 - 5.0 * 0.85
    assert hamster["thirst"] == 94.0


def test_stats_never_go_negative_and_health_has_a_floor():
    hamster = make_hamster(
        hunger=0.0, thirst=0.0, energy=0.0, hygiene=0.0, morale=0.0, health=10.0
    )
    stats.apply_elapsed(hamster, 200 * HOUR)
    for key in config.STAT_KEYS:
        assert 0.0 <= hamster[key] <= 100.0
    assert hamster["health"] == config.HEALTH_MIN
    assert hamster["sick"] == 1


def test_offline_decay_is_capped_at_48_hours():
    short = stats.apply_elapsed(make_hamster(), config.OFFLINE_CAP_HOURS * HOUR)
    long = stats.apply_elapsed(make_hamster(), 30 * 24 * HOUR)
    for key in config.STAT_KEYS:
        assert short[key] == long[key]
    assert short["sleeping"] == 0


def test_sleep_recovers_energy_then_wakes_up():
    hamster = make_hamster(energy=30.0, sleeping=1, sleep_remaining=3 * HOUR)
    stats.apply_elapsed(hamster, HOUR)
    assert hamster["sleeping"] == 1
    assert hamster["sleep_remaining"] == 2 * HOUR
    assert hamster["energy"] == 30.0 + config.SLEEP_ENERGY_PER_HOUR
    assert hamster["hunger"] == 100.0 - config.SLEEP_DECAY_PER_HOUR["hunger"]
    assert hamster["thirst"] == 100.0 - config.SLEEP_DECAY_PER_HOUR["thirst"]
    assert hamster["hygiene"] == 100.0 - config.SLEEP_DECAY_PER_HOUR["hygiene"]

    stats.apply_elapsed(hamster, 2 * HOUR)
    assert hamster["sleeping"] == 0
    assert hamster["sleep_remaining"] == 0.0
    assert hamster["energy"] == 30.0 + 3 * config.SLEEP_ENERGY_PER_HOUR


def test_single_long_step_splits_sleep_and_awake_time():
    hamster = make_hamster(energy=30.0, sleeping=1, sleep_remaining=3 * HOUR)
    stats.apply_elapsed(hamster, 4 * HOUR)
    assert hamster["sleeping"] == 0
    assert hamster["sleep_remaining"] == 0.0
    # 3 h asleep (+20/h) then 1 h awake (-4/h)
    assert hamster["energy"] == 30.0 + 3 * config.SLEEP_ENERGY_PER_HOUR - config.DECAY_PER_HOUR["energy"]
    # 3 h of light sleep decay then 1 h of normal decay
    expected_hunger = 100.0 - 3 * config.SLEEP_DECAY_PER_HOUR["hunger"] - config.DECAY_PER_HOUR["hunger"]
    assert hamster["hunger"] == expected_hunger


def test_health_recovers_when_needs_are_good():
    hamster = stats.apply_elapsed(make_hamster(health=50.0, hunger=90.0, thirst=90.0, hygiene=90.0, morale=90.0), HOUR)
    assert hamster["health"] == 50.0 + config.HEALTH_RECOVERY_PER_HOUR


def test_health_decays_when_a_need_is_empty():
    hamster = stats.apply_elapsed(make_hamster(hunger=0.0), HOUR)
    assert hamster["health"] == 100.0 - config.HEALTH_DECAY_PER_CRITICAL_HOUR


def test_multiple_critical_needs_decay_health_faster():
    hamster = stats.apply_elapsed(make_hamster(hunger=0.0, thirst=0.0), HOUR)
    assert hamster["health"] == 100.0 - 2 * config.HEALTH_DECAY_PER_CRITICAL_HOUR


def test_hamster_becomes_sick_when_health_is_low():
    hamster = stats.apply_elapsed(make_hamster(health=21.0, hunger=0.0), HOUR)
    assert hamster["health"] == 21.0 - config.HEALTH_DECAY_PER_CRITICAL_HOUR
    assert hamster["sick"] == 1


def test_hamster_stays_healthy_when_health_is_fine():
    hamster = stats.apply_elapsed(make_hamster(health=60.0, hunger=0.0), HOUR)
    assert hamster["sick"] == 0
    assert hamster["health"] == 60.0 - config.HEALTH_DECAY_PER_CRITICAL_HOUR


def test_sick_hamster_does_not_recover_and_loses_health():
    hamster = stats.apply_elapsed(make_hamster(health=50.0, sick=1), HOUR)
    assert hamster["sick"] == 1
    assert hamster["health"] == 50.0 - config.HEALTH_DECAY_SICK_HOUR
    assert hamster["morale"] == 100.0 - config.DECAY_PER_HOUR["morale"] - config.SICK_MORALE_EXTRA_PER_HOUR


def test_stage_for_age():
    assert stats.stage_for_age(0) == "baby"
    assert stats.stage_for_age(23.9 * HOUR) == "baby"
    assert stats.stage_for_age(24 * HOUR) == "young"
    assert stats.stage_for_age(47.9 * HOUR) == "young"
    assert stats.stage_for_age(48 * HOUR) == "adult"
    assert stats.stage_for_age(5000 * HOUR) == "adult"


def test_age_grows_and_stage_changes():
    hamster = make_hamster(age_seconds=23.5 * HOUR, stage="baby", owned=True)
    stats.apply_elapsed(hamster, HOUR)
    assert hamster["stage"] == "young"
    assert hamster["age_seconds"] == 24.5 * HOUR


def test_cooldowns_tick_down():
    hamster = make_hamster(cooldowns={"pet": 300.0, "play": 60.0})
    stats.apply_elapsed(hamster, 120.0)
    assert hamster["cooldowns"] == {"pet": 180.0}
    stats.apply_elapsed(hamster, 200.0)
    assert hamster["cooldowns"] == {}
    assert hamster["sleeping"] == 0


def test_cage_cleanliness_decays():
    cage = {"cleanliness": 100.0, "cooldowns": {"clean": 5 * HOUR}}
    stats.decay_cage(cage, 2 * HOUR)
    assert cage["cleanliness"] == 100.0 - 2 * config.CAGE_CLEANLINESS_DECAY_PER_HOUR
    assert cage["cooldowns"] == {"clean": 3 * HOUR}
    stats.decay_cage(cage, 10 * HOUR)
    assert cage["cleanliness"] == 100.0 - 12 * config.CAGE_CLEANLINESS_DECAY_PER_HOUR
    assert cage["cooldowns"] == {}
