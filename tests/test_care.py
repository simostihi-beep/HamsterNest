"""Tests for care actions: items, water, petting, play, sleep, cleaning, medicine."""

import random
import sqlite3

import pytest

import config
from game.logic import hamsters as logic
from game.logic.errors import GameError

HOUR = 3600.0


def prepare(conn, **stats):
    """Adopt one hamster with a neutral personality and chosen stats."""
    result = logic.adopt(conn, 1, rng=random.Random(21))
    hamster_id = result["hamster"]["id"]
    conn.execute("UPDATE hamsters SET personality = 'curious' WHERE id = ?", (hamster_id,))
    if stats:
        assignments = ", ".join(key + " = ?" for key in stats)
        conn.execute(
            "UPDATE hamsters SET " + assignments + " WHERE id = ?",
            (*[float(value) for value in stats.values()], hamster_id),
        )
    conn.commit()
    return hamster_id


def test_feed_consumes_food_and_raises_stats(game):
    hamster_id = prepare(game, hunger=50.0, morale=50.0)
    before = logic.inventory_quantity(game, "sunflower_seeds")

    result = logic.care(game, hamster_id, "use_item", "sunflower_seeds")

    assert result["animation"] == "eating"
    assert result["hamster"]["stats"]["hunger"] == pytest.approx(50.0 + 15.0)
    assert result["hamster"]["stats"]["morale"] == pytest.approx(52.0)
    assert result["hamster"]["affection"] == pytest.approx(
        config.ADOPT_START_AFFECTION + config.FEED_AFFECTION
    )
    assert logic.inventory_quantity(game, "sunflower_seeds") == before - 1
    assert "Biscuit" in result["message"] or result["hamster"]["name"] in result["message"]


def test_feed_without_food_is_rejected(game):
    hamster_id = prepare(game, hunger=40.0)
    game.execute("UPDATE inventory SET quantity = 0 WHERE item_id = 'sunflower_seeds'")
    game.commit()

    with pytest.raises(GameError) as excinfo:
        logic.care(game, hamster_id, "use_item", "sunflower_seeds")
    assert excinfo.value.code == "no_item"
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["hunger"] == 40.0


def test_unknown_item_is_rejected(game):
    hamster_id = prepare(game)
    for bad_item in ("pizza", None, ""):
        with pytest.raises(GameError) as excinfo:
            logic.care(game, hamster_id, "use_item", bad_item)
        assert excinfo.value.code == "no_item"


def test_water_restores_thirst_and_has_a_cooldown(game, fake_clock):
    hamster_id = prepare(game, thirst=20.0)

    result = logic.care(game, hamster_id, "water")
    assert result["hamster"]["stats"]["thirst"] == pytest.approx(90.0)
    assert result["hamster"]["cooldowns"]["water"] == pytest.approx(config.CARE_COOLDOWNS["water"])

    with pytest.raises(GameError) as excinfo:
        logic.care(game, hamster_id, "water")
    assert excinfo.value.code == "cooldown"
    assert excinfo.value.params["seconds"] == int(config.CARE_COOLDOWNS["water"])

    fake_clock.advance(config.CARE_COOLDOWNS["water"] - 100)
    with pytest.raises(GameError) as excinfo:
        logic.care(game, hamster_id, "water")
    assert excinfo.value.code == "cooldown"
    assert excinfo.value.params["seconds"] == 100

    fake_clock.advance(101)
    result = logic.care(game, hamster_id, "water")
    assert result["hamster"]["stats"]["thirst"] == pytest.approx(100.0)
    assert "water" not in result["hamster"]["cooldowns"] or result["hamster"]["cooldowns"]["water"] > 0


def test_water_cooldown_runs_faster_with_time_scale(game, fake_clock):
    hamster_id = prepare(game, thirst=20.0)
    logic.care(game, hamster_id, "water")
    logic.set_time_scale(game, 60)
    fake_clock.advance(10)  # 10 real seconds = 600 game seconds
    result = logic.care(game, hamster_id, "water")
    assert result["hamster"]["stats"]["thirst"] > 80.0


def test_pet_raises_morale_and_affection_with_cooldown(game):
    hamster_id = prepare(game, morale=50.0)
    result = logic.care(game, hamster_id, "pet")
    assert result["hamster"]["stats"]["morale"] == pytest.approx(50.0 + config.PET_MORALE)
    assert result["hamster"]["affection"] == pytest.approx(
        config.ADOPT_START_AFFECTION + config.PET_AFFECTION
    )
    assert result["animation"] == "happy"

    with pytest.raises(GameError) as excinfo:
        logic.care(game, hamster_id, "pet")
    assert excinfo.value.code == "cooldown"


def test_personality_boosts_affection_gain(game):
    hamster_id = prepare(game, morale=50.0)
    game.execute("UPDATE hamsters SET personality = 'cuddly' WHERE id = ?", (hamster_id,))
    game.commit()
    result = logic.care(game, hamster_id, "pet")
    assert result["hamster"]["affection"] == pytest.approx(
        config.ADOPT_START_AFFECTION + config.PET_AFFECTION * 1.3
    )


def test_play_costs_energy_and_raises_morale(game):
    hamster_id = prepare(game, energy=100.0, morale=50.0, hygiene=100.0)
    result = logic.care(game, hamster_id, "play")
    hamster = result["hamster"]
    assert result["animation"] == "playing"
    assert hamster["stats"]["energy"] == pytest.approx(100.0 - config.PLAY_ENERGY_COST)
    # "curious" personality enjoys play more (play_morale 1.25).
    assert hamster["stats"]["morale"] == pytest.approx(50.0 + config.PLAY_MORALE * 1.25)
    assert hamster["stats"]["hygiene"] == pytest.approx(100.0 - config.PLAY_HYGIENE_COST)
    assert hamster["affection"] == pytest.approx(
        config.ADOPT_START_AFFECTION + config.PLAY_AFFECTION
    )
    assert hamster["cooldowns"]["play"] == pytest.approx(config.CARE_COOLDOWNS["play"])


def test_play_blocked_when_too_tired(game):
    hamster_id = prepare(game, energy=config.PLAY_MIN_ENERGY - 1, morale=50.0)
    with pytest.raises(GameError) as excinfo:
        logic.care(game, hamster_id, "play")
    assert excinfo.value.code == "too_tired"
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["morale"] == 50.0
    assert "play" not in hamster["cooldowns"]


def test_sleep_blocks_other_actions_until_wake_up(game, fake_clock):
    hamster_id = prepare(game, energy=50.0)
    result = logic.care(game, hamster_id, "sleep")
    assert result["hamster"]["sleeping"] is True
    assert result["hamster"]["sleep_remaining"] == pytest.approx(config.SLEEP_DURATION_HOURS * HOUR)

    with pytest.raises(GameError) as excinfo:
        logic.care(game, hamster_id, "pet")
    assert excinfo.value.code == "asleep"

    with pytest.raises(GameError) as excinfo:
        logic.care(game, hamster_id, "sleep")
    assert excinfo.value.code == "already_asleep"

    fake_clock.advance(config.SLEEP_DURATION_HOURS * HOUR)
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["sleeping"] == 0
    assert hamster["energy"] == pytest.approx(100.0)  # 50 + 3 * 20, capped at 100

    result = logic.care(game, hamster_id, "pet")
    assert result["hamster"]["sleeping"] is False


def test_clean_resets_cage_and_boosts_hygiene(game, fake_clock):
    hamster_id = prepare(game, hygiene=30.0, morale=50.0)
    game.execute("UPDATE cages SET cleanliness = 40 WHERE id = 1")
    game.commit()

    result = logic.care(game, hamster_id, "clean")
    assert result["hamster"]["stats"]["hygiene"] == pytest.approx(
        30.0 + config.CLEAN_HYGIENE_RESTORE
    )
    assert result["hamster"]["stats"]["morale"] == pytest.approx(50.0 + config.CLEAN_MORALE_BONUS)
    cage = logic.player_info(game)["cages"][0]
    assert cage["cleanliness"] == pytest.approx(config.CAGE_CLEANLINESS_START)
    assert cage["cooldowns"]["clean"] == pytest.approx(config.CARE_COOLDOWNS["clean"])

    with pytest.raises(GameError) as excinfo:
        logic.care(game, hamster_id, "clean")
    assert excinfo.value.code == "cooldown"

    fake_clock.advance(config.CARE_COOLDOWNS["clean"] + 1)
    result = logic.care(game, hamster_id, "clean")
    assert result["animation"] == "happy"


def test_medicine_cures_a_sick_hamster(game):
    hamster_id = prepare(game, sick=1, health=10.0)
    assert logic.inventory_quantity(game, "medicine") == 1

    result = logic.care(game, hamster_id, "use_item", "medicine")
    assert result["hamster"]["sick"] is False
    assert result["hamster"]["stats"]["health"] == pytest.approx(config.MEDICINE_HEALTH_FLOOR)
    assert logic.inventory_quantity(game, "medicine") == 0
    assert result["animation"] == "happy"


def test_medicine_health_bonus_when_not_at_floor(game):
    hamster_id = prepare(game, sick=1, health=30.0)
    result = logic.care(game, hamster_id, "use_item", "medicine")
    # max(30 + 30, floor 45) = 60
    assert result["hamster"]["stats"]["health"] == pytest.approx(60.0)


def test_medicine_on_healthy_hamster_is_rejected(game):
    hamster_id = prepare(game, sick=0, health=70.0)
    with pytest.raises(GameError) as excinfo:
        logic.care(game, hamster_id, "use_item", "medicine")
    assert excinfo.value.code == "not_sick"
    assert logic.inventory_quantity(game, "medicine") == 1
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["health"] == 70.0


def test_medicine_without_stock_is_rejected(game):
    hamster_id = prepare(game, sick=1, health=25.0)
    game.execute("UPDATE inventory SET quantity = 0 WHERE item_id = 'medicine'")
    game.commit()
    with pytest.raises(GameError) as excinfo:
        logic.care(game, hamster_id, "use_item", "medicine")
    assert excinfo.value.code == "no_item"
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["sick"] == 1


def test_care_items_apply_their_effects(game):
    hamster_id = prepare(game, hygiene=40.0, morale=50.0, health=60.0, energy=50.0)
    logic.add_item(game, "herbal_bath", 1)
    logic.add_item(game, "vitamin_drop", 1)
    game.commit()

    bath = logic.care(game, hamster_id, "use_item", "herbal_bath")
    assert bath["hamster"]["stats"]["hygiene"] == pytest.approx(40.0 + 35.0)
    assert bath["hamster"]["stats"]["morale"] == pytest.approx(53.0)
    assert logic.inventory_quantity(game, "herbal_bath") == 0

    vitamins = logic.care(game, hamster_id, "use_item", "vitamin_drop")
    assert vitamins["hamster"]["stats"]["health"] == pytest.approx(72.0)
    assert vitamins["hamster"]["stats"]["energy"] == pytest.approx(62.0)


def test_stats_are_clamped_at_100(game):
    hamster_id = prepare(game, hunger=98.0, morale=99.0, affection=99.5, health=99.0, thirst=50.0)
    result = logic.care(game, hamster_id, "use_item", "sunflower_seeds")
    assert result["hamster"]["stats"]["hunger"] == 100.0
    assert result["hamster"]["stats"]["morale"] == 100.0
    assert result["hamster"]["stats"]["health"] <= 100.0
    assert result["hamster"]["affection"] <= config.AFFECTION_MAX


def test_unknown_action_is_rejected(game):
    hamster_id = prepare(game)
    with pytest.raises(GameError) as excinfo:
        logic.care(game, hamster_id, "dance")
    assert excinfo.value.code == "unknown_action"


def test_care_on_missing_hamster_is_rejected(game):
    with pytest.raises(GameError) as excinfo:
        logic.care(game, 9999, "pet")
    assert excinfo.value.code == "hamster_not_found"


def test_inventory_cannot_go_negative(game):
    with pytest.raises(sqlite3.IntegrityError):
        game.execute("UPDATE inventory SET quantity = -1 WHERE item_id = 'sunflower_seeds'")


def test_rename(game):
    hamster_id = prepare(game)
    result = logic.rename(game, hamster_id, "  Peanut  ")
    assert result["hamster"]["name"] == "Peanut"
    assert logic.get_hamster(game, hamster_id)["name"] == "Peanut"


def test_rename_rejects_empty_or_too_long_names(game):
    hamster_id = prepare(game)
    original = logic.get_hamster(game, hamster_id)["name"]
    for bad in ("", "   ", None, "x" * (config.MAX_NAME_LENGTH + 1)):
        with pytest.raises(GameError) as excinfo:
            logic.rename(game, hamster_id, bad)
        assert excinfo.value.code == "invalid_name"
    assert logic.get_hamster(game, hamster_id)["name"] == original
