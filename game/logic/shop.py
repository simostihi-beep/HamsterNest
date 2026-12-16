"""Shop: catalogue with prices and locks, purchases, and the daily seed gift."""

import time

import config
from .. import db, i18n
from . import clock
from .errors import GameError
from .inventory import add_item

CATEGORY_ORDER = {name: index for index, name in enumerate(config.SHOP_CATEGORIES)}


# ---------------------------------------------------------------------------
# Daily gift
# ---------------------------------------------------------------------------
def utc_day(now=None):
    """Return the UTC calendar day (YYYY-MM-DD) for a timestamp."""
    now = clock.real_now() if now is None else now
    return time.strftime("%Y-%m-%d", time.gmtime(float(now)))


def daily_bonus_info(conn, now=None):
    day = utc_day(now)
    last = db.get_setting(conn, "last_bonus_day", "")
    return {"available": last != day, "amount": config.DAILY_BONUS_SEEDS, "day": day}


def claim_daily_bonus(conn, now=None):
    """Give the daily seed gift once per UTC day."""
    day = utc_day(now)
    last = db.get_setting(conn, "last_bonus_day", "")
    if last == day:
        raise GameError("daily_bonus_claimed")
    seeds = db.get_int(conn, "seeds", config.STARTING_SEEDS) + config.DAILY_BONUS_SEEDS
    db.set_setting(conn, "seeds", seeds)
    db.set_setting(conn, "last_bonus_day", day)
    conn.commit()
    return {
        "amount": config.DAILY_BONUS_SEEDS,
        "seeds": seeds,
        "day": day,
        "message": i18n.t("bonus.claimed", amount=config.DAILY_BONUS_SEEDS),
    }


# ---------------------------------------------------------------------------
# Catalogue and purchases
# ---------------------------------------------------------------------------
def public_shop(conn):
    """List every shop item with local names, owned counts and lock state."""
    placed = {}
    for row in conn.execute(
        "SELECT item_id, COUNT(*) AS c FROM cage_items GROUP BY item_id"
    ).fetchall():
        placed[row["item_id"]] = int(row["c"])

    owned = {}
    for row in conn.execute("SELECT item_id, quantity FROM inventory").fetchall():
        owned[row["item_id"]] = int(row["quantity"])

    level = db.get_int(conn, "player_level", config.STARTING_LEVEL)
    items = []
    for item_id, spec in config.ITEMS.items():
        entry = dict(spec)
        entry["effects"] = dict(spec.get("effects", {}))
        entry["id"] = item_id
        entry["name"] = i18n.t("item." + item_id + ".name")
        entry["desc"] = i18n.t("item." + item_id + ".desc")
        entry["owned"] = owned.get(item_id, 0)
        entry["placed"] = placed.get(item_id, 0)
        entry["unlocked"] = spec.get("level", 1) <= level
        items.append(entry)
    items.sort(key=lambda entry: (CATEGORY_ORDER.get(entry["category"], 99), entry["price"], entry["name"]))
    return items


def _clean_quantity(quantity):
    if quantity is None or isinstance(quantity, bool):
        raise GameError("invalid_quantity", max=config.MAX_PURCHASE_QUANTITY)
    if isinstance(quantity, float):
        if not quantity.is_integer():
            raise GameError("invalid_quantity", max=config.MAX_PURCHASE_QUANTITY)
        quantity = int(quantity)
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        raise GameError("invalid_quantity", max=config.MAX_PURCHASE_QUANTITY)
    if quantity < 1 or quantity > config.MAX_PURCHASE_QUANTITY:
        raise GameError("invalid_quantity", max=config.MAX_PURCHASE_QUANTITY)
    return quantity


def buy(conn, item_id, quantity=1):
    """Buy an item from the shop. Validates the level, quantity and seed balance."""
    item = config.ITEMS.get(item_id) if isinstance(item_id, str) else None
    if item is None:
        raise GameError("item_not_found")
    quantity = _clean_quantity(quantity)

    needed_level = int(item.get("level", 1))
    level = db.get_int(conn, "player_level", config.STARTING_LEVEL)
    if needed_level > level:
        raise GameError(
            "item_locked", name=i18n.t("item." + item_id + ".name"), level=needed_level
        )

    cost = int(item["price"]) * quantity
    seeds = db.get_int(conn, "seeds", config.STARTING_SEEDS)
    if seeds < cost:
        raise GameError("not_enough_seeds", needed=cost, seeds=seeds)

    db.set_setting(conn, "seeds", seeds - cost)
    add_item(conn, item_id, quantity)
    conn.commit()
    return {
        "item_id": item_id,
        "quantity": quantity,
        "cost": cost,
        "seeds": seeds - cost,
        "message": i18n.t(
            "shop.bought", name=i18n.t("item." + item_id + ".name"), cost=cost, quantity=quantity
        ),
    }
