"""Tests for cage item placement, comfort morale and toy play bonuses."""

import random

import pytest

import config
from game.logic import cages, stats
from game.logic import hamsters as logic
from game.logic.errors import GameError

HOUR = 3600.0


def adopt(conn, **values):
    result = logic.adopt(conn, 1, rng=random.Random(21))
    hamster_id = result["hamster"]["id"]
    conn.execute("UPDATE hamsters SET personality = 'curious' WHERE id = ?", (hamster_id,))
    base = {"hunger": 90.0, "thirst": 90.0, "energy": 90.0, "hygiene": 90.0, "morale": 50.0, "health": 90.0}
    base.update({key: float(value) for key, value in values.items()})
    assignments = ", ".join(key + " = ?" for key in base)
    conn.execute("UPDATE hamsters SET " + assignments + " WHERE id = ?", (*base.values(), hamster_id))
    conn.commit()
    return hamster_id


def stock(conn, item_id, quantity=1):
    logic.add_item(conn, item_id, quantity)
    conn.commit()


# ---------------------------------------------------------------------------
# Placement
# ---------------------------------------------------------------------------
def test_place_item_moves_it_from_bag_to_cage(game):
    stock(game, "soft_bedding")
    placed = cages.place_item(game, 1, "soft_bedding")
    assert placed["item_id"] == "soft_bedding"
    assert placed["cage_id"] == 1
    assert placed["name"] == "Soft Bedding"
    assert placed["slot"] == "bedding"
    assert placed["comfort"] == 1
    assert 0.0 <= placed["x"] <= 100.0
    assert 0.0 <= placed["y"] <= 100.0
    assert logic.inventory_quantity(game, "soft_bedding") == 0

    overview = cages.cage_overview(game)
    assert overview[0]["items"][0]["id"] == placed["id"]
    assert overview[0]["comfort"] == 1


def test_place_item_with_explicit_position_clamps_to_cage(game):
    stock(game, "little_lamp", 2)
    exact = cages.place_item(game, 1, "little_lamp", 25.5, 30)
    assert exact["x"] == pytest.approx(25.5)
    assert exact["y"] == pytest.approx(30.0)

    clamped = cages.place_item(game, 1, "little_lamp", 150, -20)
    assert clamped["x"] == config.ITEM_POSITION_MAX
    assert clamped["y"] == config.ITEM_POSITION_MIN


@pytest.mark.parametrize("bad", ["left", "", None, True, float("nan")])
def test_place_item_with_bad_position_is_rejected(game, bad):
    stock(game, "soft_bedding")
    with pytest.raises(GameError) as excinfo:
        cages.place_item(game, 1, "soft_bedding", bad, "top" if bad != float("nan") else 10)
    assert excinfo.value.code == "bad_position"
    assert logic.inventory_quantity(game, "soft_bedding") == 1
    assert cages.placed_items(game, 1) == []


def test_place_item_without_stock_is_rejected(game):
    with pytest.raises(GameError) as excinfo:
        cages.place_item(game, 1, "soft_bedding")
    assert excinfo.value.code == "no_item"
    assert cages.placed_items(game, 1) == []


@pytest.mark.parametrize("item_id", ["sunflower_seeds", "medicine", "crown", "dragon_egg", None])
def test_place_item_rejects_things_that_are_not_cage_items(game, item_id):
    stock(game, item_id if isinstance(item_id, str) else "soft_bedding")
    with pytest.raises(GameError) as excinfo:
        cages.place_item(game, 1, item_id)
    assert excinfo.value.code == "not_placeable"
    assert cages.placed_items(game, 1) == []


def test_place_item_needs_an_unlocked_cage(game):
    stock(game, "soft_bedding")
    with pytest.raises(GameError) as excinfo:
        cages.place_item(game, 99, "soft_bedding")
    assert excinfo.value.code == "cage_not_found"

    game.execute("UPDATE cages SET unlocked = 0 WHERE id = 1")
    game.commit()
    with pytest.raises(GameError) as excinfo:
        cages.place_item(game, 1, "soft_bedding")
    assert excinfo.value.code == "cage_locked"
    assert logic.inventory_quantity(game, "soft_bedding") == 1


def test_cage_slot_limits_are_enforced(game):
    stock(game, "little_lamp", 5)
    for _ in range(config.CAGE_SLOT_LIMITS["decor"]):
        cages.place_item(game, 1, "little_lamp")
    with pytest.raises(GameError) as excinfo:
        cages.place_item(game, 1, "little_lamp")
    assert excinfo.value.code == "slot_full"
    assert logic.inventory_quantity(game, "little_lamp") == 1

    stock(game, "running_wheel", 2)
    cages.place_item(game, 1, "running_wheel")
    with pytest.raises(GameError) as excinfo:
        cages.place_item(game, 1, "running_wheel")
    assert excinfo.value.code == "slot_full"

    stock(game, "ball_toy", 4)
    for _ in range(config.CAGE_SLOT_LIMITS["toy"]):
        cages.place_item(game, 1, "ball_toy")
    with pytest.raises(GameError) as excinfo:
        cages.place_item(game, 1, "ball_toy")
    assert excinfo.value.code == "slot_full"
    assert logic.inventory_quantity(game, "ball_toy") == 1


def test_default_positions_vary_for_decor(game):
    stock(game, "little_lamp", 2)
    first = cages.place_item(game, 1, "little_lamp")
    second = cages.place_item(game, 1, "little_lamp")
    assert (first["x"], first["y"]) != (second["x"], second["y"])


def test_placed_item_shows_up_in_shop_counts(game):
    stock(game, "cosy_bed")
    cages.place_item(game, 1, "cosy_bed")
    by_id = {entry["id"]: entry for entry in logic.get_state(game)["shop"]}
    assert by_id["cosy_bed"]["owned"] == 0
    assert by_id["cosy_bed"]["placed"] == 1


# ---------------------------------------------------------------------------
# Moving and picking up
# ---------------------------------------------------------------------------
def test_move_item_saves_new_position_and_clamps(game):
    stock(game, "little_lamp")
    placed = cages.place_item(game, 1, "little_lamp")
    moved = cages.move_item(game, placed["id"], 12.5, 88.5)
    assert moved["x"] == pytest.approx(12.5)
    assert moved["y"] == pytest.approx(88.5)
    assert cages.placed_items(game, 1)[0]["x"] == pytest.approx(12.5)

    clamped = cages.move_item(game, placed["id"], 200, -5)
    assert clamped["x"] == config.ITEM_POSITION_MAX
    assert clamped["y"] == config.ITEM_POSITION_MIN

    with pytest.raises(GameError) as excinfo:
        cages.move_item(game, placed["id"], "left", 10)
    assert excinfo.value.code == "bad_position"
    assert cages.placed_items(game, 1)[0]["x"] == config.ITEM_POSITION_MAX


def test_move_missing_item_is_rejected(game):
    with pytest.raises(GameError) as excinfo:
        cages.move_item(game, 999, 10, 10)
    assert excinfo.value.code == "placed_item_not_found"


def test_move_item_in_locked_cage_is_rejected(game):
    stock(game, "little_lamp")
    placed = cages.place_item(game, 1, "little_lamp")
    game.execute("UPDATE cages SET unlocked = 0 WHERE id = 1")
    game.commit()
    with pytest.raises(GameError) as excinfo:
        cages.move_item(game, placed["id"], 10, 10)
    assert excinfo.value.code == "cage_locked"


def test_remove_item_returns_it_to_the_bag(game):
    stock(game, "little_lamp")
    placed = cages.place_item(game, 1, "little_lamp")
    result = cages.remove_item(game, placed["id"])
    assert result["item_id"] == "little_lamp"
    assert result["name"] == "Little Lamp"
    assert logic.inventory_quantity(game, "little_lamp") == 1
    assert cages.placed_items(game, 1) == []

    with pytest.raises(GameError) as excinfo:
        cages.remove_item(game, placed["id"])
    assert excinfo.value.code == "placed_item_not_found"


def test_cage_overview_lists_items_and_hamsters(game):
    hamster_id = adopt(game)
    stock(game, "soft_bedding")
    cages.place_item(game, 1, "soft_bedding")
    overview = cages.cage_overview(game)
    assert len(overview) == 1
    cage = overview[0]
    assert cage["id"] == 1
    assert cage["name"] == "Cosy Corner"
    assert cage["cleanliness"] == pytest.approx(config.CAGE_CLEANLINESS_START)
    assert cage["comfort"] == 1
    assert cage["hamster_ids"] == [hamster_id]
    assert len(cage["items"]) == 1


# ---------------------------------------------------------------------------
# Comfort morale and play bonuses
# ---------------------------------------------------------------------------
def test_tick_without_items_keeps_normal_morale_decay(game, fake_clock):
    hamster_id = adopt(game, morale=50.0)
    fake_clock.advance(HOUR)
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["morale"] == pytest.approx(50.0 - config.DECAY_PER_HOUR["morale"])


def test_comfort_points_raise_morale_during_tick(game, fake_clock):
    hamster_id = adopt(game, morale=50.0)
    stock(game, "little_lamp")
    stock(game, "flower_pot")
    cages.place_item(game, 1, "little_lamp")
    cages.place_item(game, 1, "flower_pot")
    comfort = config.ITEMS["little_lamp"]["comfort"] + config.ITEMS["flower_pot"]["comfort"]

    fake_clock.advance(HOUR)
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    expected = 50.0 - config.DECAY_PER_HOUR["morale"] + comfort * config.COMFORT_MORALE_PER_HOUR
    assert hamster["morale"] == pytest.approx(expected)


def test_apply_elapsed_comfort_is_linear_and_capped():
    base = {
        "personality": "curious", "hunger": 50.0, "thirst": 50.0, "energy": 50.0,
        "hygiene": 50.0, "morale": 50.0, "health": 90.0, "sick": 0, "sleeping": 0,
        "sleep_remaining": 0.0, "cooldowns": {},
    }
    plain = stats.apply_elapsed(dict(base), 2 * HOUR)
    comfy = stats.apply_elapsed(dict(base), 2 * HOUR, comfort=10)
    assert plain["morale"] == pytest.approx(50.0 - 2 * config.DECAY_PER_HOUR["morale"])
    assert comfy["morale"] == pytest.approx(plain["morale"] + 10 * config.COMFORT_MORALE_PER_HOUR * 2)

    comfy_full = stats.apply_elapsed(dict(base), HOUR, comfort=1000)
    assert comfy_full["morale"] == config.STAT_MAX


def test_items_in_other_cages_do_not_add_comfort(game, fake_clock):
    hamster_id = adopt(game, morale=50.0)
    game.execute(
        "INSERT INTO cages (name, cleanliness, unlocked, cooldowns) VALUES ('Sunny Nook', 100, 1, '{}')"
    )
    game.commit()
    stock(game, "wooden_house")
    game.execute("UPDATE settings SET value = '2' WHERE key = 'player_level'")
    game.commit()
    placed = cages.place_item(game, 2, "wooden_house")

    fake_clock.advance(HOUR)
    logic.tick(game)
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["morale"] == pytest.approx(50.0 - config.DECAY_PER_HOUR["morale"])
    assert placed["cage_id"] == 2


def test_play_without_items_uses_playing_animation(game):
    hamster_id = adopt(game, morale=50.0, energy=90.0)
    result = logic.care(game, hamster_id, "play")
    assert result["animation"] == "playing"
    expected = 50.0 + config.PLAY_MORALE * 1.25
    assert logic.get_hamster(game, hamster_id)["morale"] == pytest.approx(expected)


def test_play_with_wheel_uses_running_animation_and_toys_add_morale(game):
    hamster_id = adopt(game, morale=50.0, energy=90.0)
    for item_id in ("ball_toy", "tunnel", "running_wheel"):
        stock(game, item_id)
        cages.place_item(game, 1, item_id)
    result = logic.care(game, hamster_id, "play")
    assert result["animation"] == "running"
    hamster = logic.get_hamster(game, hamster_id)
    expected = 50.0 + config.PLAY_MORALE * 1.25 * (1.0 + 2 * config.PLAY_TOY_MORALE_BONUS)
    assert hamster["morale"] == pytest.approx(expected)
    assert hamster["energy"] == pytest.approx(90.0 - config.PLAY_ENERGY_COST)


def test_toys_in_another_cage_do_not_boost_play(game):
    hamster_id = adopt(game, morale=50.0, energy=90.0)
    game.execute(
        "INSERT INTO cages (name, cleanliness, unlocked, cooldowns) VALUES ('Sunny Nook', 100, 1, '{}')"
    )
    game.commit()
    stock(game, "ball_toy")
    cages.place_item(game, 2, "ball_toy")
    result = logic.care(game, hamster_id, "play")
    assert result["animation"] == "playing"
    hamster = logic.get_hamster(game, hamster_id)
    assert hamster["morale"] == pytest.approx(50.0 + config.PLAY_MORALE * 1.25)


# ---------------------------------------------------------------------------
# State snapshot
# ---------------------------------------------------------------------------
def test_state_includes_shop_cage_view_and_daily_bonus(game):
    stock(game, "soft_bedding")
    cages.place_item(game, 1, "soft_bedding")
    state = logic.get_state(game)
    assert {"player", "hamsters", "shelter", "inventory", "items", "shop", "cage_view"} <= set(state)
    assert state["player"]["daily_bonus"]["available"] is True
    assert state["player"]["daily_bonus"]["amount"] == config.DAILY_BONUS_SEEDS
    assert state["cage_view"][0]["items"][0]["item_id"] == "soft_bedding"
    by_id = {entry["id"]: entry for entry in state["shop"]}
    assert by_id["soft_bedding"]["placed"] == 1
