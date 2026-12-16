"""Tests for the shelter and the adoption flow."""

import random

import pytest

import config
from game import db
from game.logic import hamsters as logic
from game.logic.errors import GameError


def test_bootstrap_creates_economy_cage_inventory_and_shelter(game):
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS
    assert db.get_int(game, "time_scale") == config.DEFAULT_TIME_SCALE
    cage_count = game.execute("SELECT COUNT(*) AS c FROM cages").fetchone()["c"]
    assert cage_count == config.STARTING_CAGES
    inventory = logic.inventory_map(game)
    assert inventory == {k: v for k, v in config.STARTING_INVENTORY.items() if v > 0}
    offers = logic.shelter_offers(game)
    assert len(offers) == config.SHELTER_OFFER_COUNT
    assert [offer["slot"] for offer in offers] == [1, 2, 3]


def test_bootstrap_is_idempotent(game):
    before = logic.shelter_offers(game)
    logic.bootstrap_game(game, rng=random.Random(99))
    after = logic.shelter_offers(game)
    assert before == after
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS


def test_shelter_offers_have_valid_random_traits(game):
    offers = logic.shelter_offers(game)
    names = [offer["name"] for offer in offers]
    assert len(set(names)) == len(names)
    for offer in offers:
        assert offer["name"] in config.HAMSTER_NAMES
        assert offer["sex"] in config.HAMSTER_SEXES
        assert offer["coat"] in set(config.GENETICS["coat"]["phenotypes"].values())
        assert offer["pattern"] in set(config.GENETICS["pattern"]["phenotypes"].values())
        assert offer["personality"] in config.PERSONALITIES
        assert offer["stage"] == "adult"
        assert offer["cost"] == 0  # first adoption is free


def test_first_adoption_is_free_and_creates_an_adult_hamster(game):
    result = logic.adopt(game, 1, rng=random.Random(5))
    assert result["cost"] == 0
    assert result["seeds"] == config.STARTING_SEEDS
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS

    hamster = result["hamster"]
    assert hamster["stage"] == "adult"
    assert hamster["cage_id"] is not None
    assert hamster["stats"]["hunger"] == config.ADOPT_START_STATS["hunger"]
    assert hamster["stats"]["health"] == config.ADOPT_START_STATS["health"]
    assert hamster["affection"] == config.ADOPT_START_AFFECTION

    row = game.execute("SELECT * FROM hamsters WHERE id = ?", (hamster["id"],)).fetchone()
    assert row["cage_id"] is not None
    assert row["adopted_at"] == pytest.approx(1_700_000_000.0)

    # The shelter is refilled to three offers, and the adopted hamster is gone.
    offers = logic.shelter_offers(game)
    assert len(offers) == config.SHELTER_OFFER_COUNT
    assert hamster["name"] not in [offer["name"] for offer in offers]


def test_later_adoptions_cost_seeds(game):
    logic.adopt(game, 1, rng=random.Random(5))
    second = logic.adopt(game, 1, rng=random.Random(6))
    assert second["cost"] == config.ADOPTION_COST
    assert second["seeds"] == config.STARTING_SEEDS - config.ADOPTION_COST
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS - config.ADOPTION_COST
    assert logic.count_owned(game) == 2


def test_adoption_without_enough_seeds_is_rejected(game):
    logic.adopt(game, 1, rng=random.Random(5))
    db.set_setting(game, "seeds", 10)
    game.commit()

    with pytest.raises(GameError) as excinfo:
        logic.adopt(game, 1, rng=random.Random(6))
    assert excinfo.value.code == "not_enough_seeds"
    assert excinfo.value.params["needed"] == config.ADOPTION_COST

    assert db.get_int(game, "seeds") == 10
    assert logic.count_owned(game) == 1
    assert len(logic.shelter_offers(game)) == config.SHELTER_OFFER_COUNT


def test_adoption_without_space_is_rejected_and_keeps_seeds(game, monkeypatch):
    monkeypatch.setattr(config, "CAGE_CAPACITY", 1)
    logic.adopt(game, 1, rng=random.Random(5))
    seeds_before = db.get_int(game, "seeds")

    with pytest.raises(GameError) as excinfo:
        logic.adopt(game, 1, rng=random.Random(6))
    assert excinfo.value.code == "no_space"
    assert db.get_int(game, "seeds") == seeds_before
    assert logic.count_owned(game) == 1
    assert len(logic.shelter_offers(game)) == config.SHELTER_OFFER_COUNT


def test_adoption_with_empty_slot_is_rejected(game):
    with pytest.raises(GameError) as excinfo:
        logic.adopt(game, 99)
    assert excinfo.value.code == "shelter_empty"
    assert logic.count_owned(game) == 0
    assert db.get_int(game, "seeds") == config.STARTING_SEEDS


def test_adoption_with_bad_slot_value_is_rejected(game):
    with pytest.raises(GameError) as excinfo:
        logic.adopt(game, "not-a-number")
    assert excinfo.value.code == "shelter_empty"
    assert logic.count_owned(game) == 0


def test_adopted_traits_match_shelter_offer(game):
    offer = logic.shelter_offers(game)[1]
    result = logic.adopt(game, offer["slot"], rng=random.Random(7))
    hamster = result["hamster"]
    for key in ("name", "sex", "coat", "coat_gene", "pattern", "pattern_gene", "personality"):
        assert hamster[key] == offer[key]
    assert hamster["stage"] == "adult"
