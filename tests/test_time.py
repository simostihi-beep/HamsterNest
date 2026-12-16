"""Tests for server-side time: real-time decay, offline cap, time scale, growth."""

import random

import pytest

import config
from game import db
from game.logic import hamsters as logic
from game.logic.errors import GameError

HOUR = 3600.0


def adopt_with_neutral_personality(conn, **stats):
    result = logic.adopt(conn, 1, rng=random.Random(11))
    hamster_id = result["hamster"]["id"]
    conn.execute("UPDATE hamsters SET personality = 'curious' WHERE id = ?", (hamster_id,))
    values = {
        "hunger": 100.0, "thirst": 100.0, "energy": 100.0,
        "hygiene": 100.0, "morale": 100.0, "health": 100.0,
    }
    values.update({key: float(value) for key, value in stats.items()})
    assignments = ", ".join(key + " = ?" for key in values)
    conn.execute(
        "UPDATE hamsters SET " + assignments + ", sick = 0, sleeping = 0, sleep_remaining = 0 WHERE id = ?",
        (*values.values(), hamster_id),
    )
    conn.commit()
    return hamster_id


def test_stats_decay_in_real_time(game, fake_clock):
    hamster_id = adopt_with_neutral_personality(game)
    fake_clock.advance(HOUR)
    logic.tick(game)

    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["hunger"] == pytest.approx(95.0)
    assert hamster["thirst"] == pytest.approx(94.0)
    assert hamster["energy"] == pytest.approx(96.0)
    assert hamster["hygiene"] == pytest.approx(97.0)
    assert hamster["morale"] == pytest.approx(97.0)
    assert hamster["health"] == pytest.approx(100.0)


def test_tick_without_elapsed_time_changes_nothing(game):
    hamster_id = adopt_with_neutral_personality(game)
    assert logic.tick(game) == 0.0
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["hunger"] == 100.0


def test_offline_decay_is_capped_at_48_hours(game, fake_clock):
    hamster_id = adopt_with_neutral_personality(game)

    logic.tick(game, now=fake_clock.now + config.OFFLINE_CAP_HOURS * HOUR)
    after_cap = logic.get_hamster(game, hamster_id)

    adopt_with_neutral_personality_reset = (
        "UPDATE hamsters SET hunger = 100, thirst = 100, energy = 100, hygiene = 100, "
        "morale = 100, health = 100, sick = 0, sleeping = 0, sleep_remaining = 0 WHERE id = ?"
    )
    game.execute(adopt_with_neutral_personality_reset, (hamster_id,))
    game.commit()

    logic.tick(game, now=fake_clock.now + 10 * 24 * HOUR)
    after_ten_days = logic.get_hamster(game, hamster_id)

    for key in config.STAT_KEYS:
        assert after_ten_days[key] == pytest.approx(after_cap[key])
    assert after_ten_days["hunger"] == 0.0
    assert after_ten_days["sick"] == 1


def test_negative_elapsed_time_does_not_heal_or_break_stats(game, fake_clock):
    hamster_id = adopt_with_neutral_personality(game, hunger=50.0)
    fake_clock.advance(-HOUR)
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["hunger"] == 50.0


def test_time_scale_speeds_up_decay(game, fake_clock):
    hamster_id = adopt_with_neutral_personality(game)
    assert logic.set_time_scale(game, 10) == 10
    fake_clock.advance(360)  # 6 minutes real time
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["hunger"] == pytest.approx(95.0)  # one game hour
    assert hamster["thirst"] == pytest.approx(94.0)


def test_changing_time_scale_settles_old_time_first(game, fake_clock):
    hamster_id = adopt_with_neutral_personality(game)
    fake_clock.advance(HOUR)
    logic.set_time_scale(game, 60)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["hunger"] == pytest.approx(95.0)  # decayed one hour at x1
    fake_clock.advance(60)
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["hunger"] == pytest.approx(90.0)


def test_invalid_time_scale_is_rejected(game):
    for bad in (0, 7, -10, "fast", None, 10.5):
        with pytest.raises(GameError) as excinfo:
            logic.set_time_scale(game, bad)
        assert excinfo.value.code == "invalid_scale"
    assert db.get_int(game, "time_scale") == config.DEFAULT_TIME_SCALE


def test_dev_setting_can_be_disabled(game, monkeypatch):
    monkeypatch.setattr(config, "DEV_MODE", False)
    with pytest.raises(GameError) as excinfo:
        logic.set_time_scale(game, 10)
    assert excinfo.value.code == "dev_disabled"


def test_sleep_cycle_through_the_database(game, fake_clock):
    hamster_id = adopt_with_neutral_personality(game, energy=30.0)
    logic.care(game, hamster_id, "sleep")

    fake_clock.advance(HOUR)
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["sleeping"] == 1
    assert hamster["sleep_remaining"] == pytest.approx(2 * HOUR)
    assert hamster["energy"] == pytest.approx(30.0 + config.SLEEP_ENERGY_PER_HOUR)

    fake_clock.advance(2 * HOUR)
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["sleeping"] == 0
    assert hamster["sleep_remaining"] == 0.0
    assert hamster["energy"] == pytest.approx(90.0)

    fake_clock.advance(HOUR)
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["energy"] == pytest.approx(90.0 - config.DECAY_PER_HOUR["energy"])


def test_growth_stage_changes_with_game_time(game, fake_clock):
    result = logic.adopt(game, 1, rng=random.Random(12))
    hamster_id = result["hamster"]["id"]
    game.execute(
        "UPDATE hamsters SET age_seconds = ?, stage = 'baby' WHERE id = ?",
        (23.5 * HOUR, hamster_id),
    )
    game.commit()

    fake_clock.advance(HOUR)
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["stage"] == "young"

    fake_clock.advance(24 * HOUR)
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["stage"] == "adult"


def test_cage_cleanliness_decays_over_time(game, fake_clock):
    adopt_with_neutral_personality(game)
    fake_clock.advance(4 * HOUR)
    logic.tick(game)
    info = logic.player_info(game)
    cage = info["cages"][0]
    assert cage["cleanliness"] == pytest.approx(100.0 - 4 * config.CAGE_CLEANLINESS_DECAY_PER_HOUR)


def test_get_state_returns_player_hamsters_shelter_and_items(game, fake_clock):
    logic.adopt(game, 1, rng=random.Random(13))
    state = logic.get_state(game)
    assert set(state) == {"player", "hamsters", "shelter", "inventory", "items", "shop", "cage_view"}
    assert state["player"]["seeds"] == config.STARTING_SEEDS
    assert state["player"]["next_adoption_cost"] == config.ADOPTION_COST
    assert len(state["hamsters"]) == 1
    assert len(state["shelter"]) == config.SHELTER_OFFER_COUNT
    assert "sunflower_seeds" in state["items"]
    assert state["items"]["sunflower_seeds"]["name"] == "Sunflower Seeds"
    hamster = state["hamsters"][0]
    for key in ("id", "name", "sex", "coat", "pattern", "personality", "stage", "stats",
                "affection", "sick", "sleeping", "cooldowns", "hat", "accessory"):
        assert key in hamster
    assert set(hamster["stats"]) == set(config.STAT_KEYS)
