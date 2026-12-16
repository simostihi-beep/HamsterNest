"""Tests for the shop catalogue, purchase rules and the daily seed gift."""

import pytest

import config
from game import db
from game.logic import hamsters as logic
from game.logic import shop
from game.logic.errors import GameError

HOUR = 3600.0


def test_shop_lists_every_item_with_local_text_and_lock_state(game):
    items = shop.public_shop(game)
    assert {entry["id"] for entry in items} == set(config.ITEMS)
    order = [config.SHOP_CATEGORIES.index(entry["category"]) for entry in items]
    assert order == sorted(order)

    by_id = {entry["id"]: entry for entry in items}
    assert by_id["sunflower_seeds"]["name"] == "Sunflower Seeds"
    assert by_id["sunflower_seeds"]["unlocked"] is True
    assert by_id["sunflower_seeds"]["owned"] == config.STARTING_INVENTORY["sunflower_seeds"]
    assert by_id["crown"]["unlocked"] is False
    assert by_id["crown"]["level"] == 4
    for category in config.SHOP_CATEGORIES:
        assert any(entry["category"] == category for entry in items)


def test_buy_deducts_seeds_and_adds_to_inventory(game):
    result = shop.buy(game, "soft_bedding")
    assert result["cost"] == config.ITEMS["soft_bedding"]["price"]
    assert result["seeds"] == config.STARTING_SEEDS - result["cost"]
    assert result["quantity"] == 1
    assert "Soft Bedding" in result["message"]
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS - result["cost"]
    assert logic.inventory_quantity(game, "soft_bedding") == 1
    by_id = {entry["id"]: entry for entry in shop.public_shop(game)}
    assert by_id["soft_bedding"]["owned"] == 1


def test_buy_multiple_quantity(game):
    result = shop.buy(game, "sunflower_seeds", 3)
    price = config.ITEMS["sunflower_seeds"]["price"]
    assert result["quantity"] == 3
    assert result["cost"] == price * 3
    assert logic.inventory_quantity(game, "sunflower_seeds") == config.STARTING_INVENTORY["sunflower_seeds"] + 3
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS - price * 3


def test_buy_locked_item_is_rejected_until_level_is_high_enough(game):
    with pytest.raises(GameError) as excinfo:
        shop.buy(game, "crown")
    assert excinfo.value.code == "item_locked"
    assert excinfo.value.params["level"] == config.ITEMS["crown"]["level"]
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS
    assert logic.inventory_quantity(game, "crown") == 0

    db.set_setting(game, "player_level", 4)
    result = shop.buy(game, "crown")
    assert result["cost"] == config.ITEMS["crown"]["price"]
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS - config.ITEMS["crown"]["price"]
    assert logic.inventory_quantity(game, "crown") == 1


@pytest.mark.parametrize("bad_id", ["dragon_egg", "", None, 42, ["soft_bedding"]])
def test_buy_unknown_item_is_rejected(game, bad_id):
    with pytest.raises(GameError) as excinfo:
        shop.buy(game, bad_id)
    assert excinfo.value.code == "item_not_found"
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS


def test_buy_without_enough_seeds_keeps_balance_positive(game):
    price = config.ITEMS["running_wheel"]["price"]
    db.set_setting(game, "seeds", price - 1)
    with pytest.raises(GameError) as excinfo:
        shop.buy(game, "running_wheel")
    assert excinfo.value.code == "not_enough_seeds"
    assert excinfo.value.params["needed"] == price
    assert db.get_int(game, "seeds") == price - 1
    assert logic.inventory_quantity(game, "running_wheel") == 0

    db.set_setting(game, "seeds", price)
    result = shop.buy(game, "running_wheel")
    assert result["seeds"] == 0
    assert db.get_int(game, "seeds") == 0
    assert logic.inventory_quantity(game, "running_wheel") == 1


def test_buy_with_zero_seeds_is_rejected(game):
    db.set_setting(game, "seeds", 0)
    with pytest.raises(GameError) as excinfo:
        shop.buy(game, "sunflower_seeds")
    assert excinfo.value.code == "not_enough_seeds"
    assert db.get_int(game, "seeds") == 0


@pytest.mark.parametrize("bad_quantity", [0, -1, 11, 1.5, "two", None, True, False, [], {}])
def test_buy_invalid_quantity_is_rejected(game, bad_quantity):
    with pytest.raises(GameError) as excinfo:
        shop.buy(game, "sunflower_seeds", bad_quantity)
    assert excinfo.value.code == "invalid_quantity"
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS
    assert logic.inventory_quantity(game, "sunflower_seeds") == config.STARTING_INVENTORY["sunflower_seeds"]


def test_buy_accepts_maximum_quantity(game):
    db.set_setting(game, "seeds", 500)
    result = shop.buy(game, "sunflower_seeds", config.MAX_PURCHASE_QUANTITY)
    assert result["quantity"] == config.MAX_PURCHASE_QUANTITY
    assert db.get_int(game, "seeds") == 500 - config.MAX_PURCHASE_QUANTITY * config.ITEMS["sunflower_seeds"]["price"]


def test_daily_bonus_is_given_once_per_day(game, fake_clock):
    info = shop.daily_bonus_info(game)
    assert info["available"] is True
    assert info["amount"] == config.DAILY_BONUS_SEEDS

    result = shop.claim_daily_bonus(game)
    assert result["amount"] == config.DAILY_BONUS_SEEDS
    assert result["seeds"] == config.STARTING_SEEDS + config.DAILY_BONUS_SEEDS
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS + config.DAILY_BONUS_SEEDS
    assert shop.daily_bonus_info(game)["available"] is False

    with pytest.raises(GameError) as excinfo:
        shop.claim_daily_bonus(game)
    assert excinfo.value.code == "daily_bonus_claimed"
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS + config.DAILY_BONUS_SEEDS

    fake_clock.advance(24 * HOUR)
    assert shop.daily_bonus_info(game)["available"] is True
    second = shop.claim_daily_bonus(game)
    assert second["seeds"] == config.STARTING_SEEDS + 2 * config.DAILY_BONUS_SEEDS


def test_daily_bonus_day_rolls_over_at_utc_midnight(game, fake_clock):
    midnight = 1_699_920_000.0  # 2023-11-14 00:00:00 UTC
    fake_clock.now = midnight - 60.0
    first = shop.claim_daily_bonus(game)
    assert first["day"] == "2023-11-13"

    fake_clock.advance(30)
    with pytest.raises(GameError) as excinfo:
        shop.claim_daily_bonus(game)
    assert excinfo.value.code == "daily_bonus_claimed"

    fake_clock.now = midnight + 1.0
    assert shop.daily_bonus_info(game)["available"] is True
    second = shop.claim_daily_bonus(game)
    assert second["day"] == "2023-11-14"
    assert second["seeds"] == config.STARTING_SEEDS + 2 * config.DAILY_BONUS_SEEDS
