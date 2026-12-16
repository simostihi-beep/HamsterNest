"""Tests for the foundation: config, genetics, database schema and strings."""

import random

import config
from game import db, i18n
from game.logic import genetics

EXPECTED_TABLES = {
    "settings", "cages", "hamsters", "shelter", "inventory",
    "cage_items", "quests", "game_plays", "counters",
}


def test_schema_creates_all_tables(conn):
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    names = {row["name"] for row in rows}
    assert EXPECTED_TABLES <= names


def test_settings_roundtrip(conn):
    assert db.get_setting(conn, "seeds") is None
    db.set_setting(conn, "seeds", 50)
    assert db.get_setting(conn, "seeds") == "50"
    db.set_setting(conn, "seeds", 30)
    assert db.get_int(conn, "seeds") == 30
    assert db.get_int(conn, "missing", 7) == 7


def test_phenotype_follows_dominance_order():
    assert genetics.phenotype("coat", "GC") == "golden"
    assert genetics.phenotype("coat", "CS") == "cinnamon"
    assert genetics.phenotype("coat", "RS") == "sable"
    assert genetics.phenotype("coat", "RR") == "cream"
    assert genetics.phenotype("pattern", "pb") == "plain"
    assert genetics.phenotype("pattern", "bs") == "banded"
    assert genetics.phenotype("pattern", "ms") == "spotted"
    assert genetics.phenotype("pattern", "mm") == "mottled"


def test_normalize_puts_dominant_allele_first():
    assert genetics.normalize("coat", "CG") == "GC"
    assert genetics.normalize("coat", "RG") == "GR"
    assert genetics.normalize("pattern", "mb") == "bm"
    assert genetics.normalize("pattern", "sb") == "bs"


def test_random_genotype_is_always_valid():
    rng = random.Random(42)
    for _ in range(200):
        coat_gene = genetics.random_genotype("coat", rng)
        pattern_gene = genetics.random_genotype("pattern", rng)
        assert len(coat_gene) == 2
        assert set(coat_gene) <= set(config.GENETICS["coat"]["alleles"])
        assert coat_gene == genetics.normalize("coat", coat_gene)
        assert len(pattern_gene) == 2
        assert set(pattern_gene) <= set(config.GENETICS["pattern"]["alleles"])
        assert pattern_gene == genetics.normalize("pattern", pattern_gene)
        assert coat_gene[0] in config.GENETICS["coat"]["phenotypes"]
        assert genetics.phenotype("coat", coat_gene) in {"golden", "cinnamon", "sable", "cream"}
        assert genetics.phenotype("pattern", pattern_gene) in {"plain", "banded", "spotted", "mottled"}


def test_strings_load_and_format():
    assert i18n.t("app.title") == "HamsterNest"
    text = i18n.t("adopt.button_paid", cost=60)
    assert "60" in text
    # Unknown keys fall back to the key so gaps are easy to spot.
    assert i18n.t("does.not.exist") == "does.not.exist"


def test_config_has_strings_for_every_game_key():
    table = i18n.load_strings()
    for sex in config.HAMSTER_SEXES:
        assert "hamster.sex." + sex in table
    for personality in config.PERSONALITIES:
        assert "hamster.personality." + personality in table
        assert "personality." + personality + ".desc" in table
    for stage in config.GROWTH_STAGES:
        assert "hamster.stage." + stage in table
    for stat in config.STAT_KEYS:
        assert "stat." + stat in table
    for item_id in config.ITEMS:
        assert "item." + item_id + ".name" in table
        assert "item." + item_id + ".desc" in table
    for phenotype in config.GENETICS["coat"]["phenotypes"].values():
        assert "hamster.coat." + phenotype in table
    for phenotype in config.GENETICS["pattern"]["phenotypes"].values():
        assert "hamster.pattern." + phenotype in table
    for category in config.SHOP_CATEGORIES:
        assert "shop.category." + category in table
    for slot in config.CAGE_SLOT_LIMITS:
        assert "shop.slot." + slot in table
    assert "shop.slot.hat" in table
    assert "shop.slot.accessory" in table


def test_items_have_valid_shop_fields():
    for item_id, spec in config.ITEMS.items():
        assert spec["category"] in config.SHOP_CATEGORIES, item_id
        assert isinstance(spec["price"], int) and spec["price"] > 0, item_id
        assert isinstance(spec["level"], int) and spec["level"] >= 1, item_id
        assert spec["kind"] in {"consumable", "placeable", "wearable"}, item_id
        assert spec.get("icon"), item_id
        if spec["kind"] == "placeable":
            assert spec["slot"] in config.CAGE_SLOT_LIMITS, item_id
            assert spec["comfort"] > 0, item_id
        if spec["kind"] == "wearable":
            assert spec["slot"] in {"hat", "accessory"}, item_id
