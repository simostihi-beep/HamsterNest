"""Cage items: placing, moving, putting back in the bag and comfort bonuses."""

import config
from .. import i18n
from .errors import GameError
from .inventory import add_item, inventory_quantity, take_item

# Where a new item lands when no position is given (percent of the cage area).
DEFAULT_POSITIONS = {
    "bedding": [(24, 84)],
    "bed": [(18, 62)],
    "wheel": [(80, 58)],
    "house": [(50, 40)],
    "nest": [(64, 76)],
    "toy": [(36, 74), (50, 78), (62, 72)],
    "decor": [(16, 20), (34, 16), (54, 18), (74, 22)],
}


# ---------------------------------------------------------------------------
# Row helpers
# ---------------------------------------------------------------------------
def clamp_position(value):
    """Return a cage coordinate in percent, clamped to the allowed range."""
    if isinstance(value, bool):
        raise GameError("bad_position")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise GameError("bad_position")
    if number != number:  # NaN
        raise GameError("bad_position")
    return max(config.ITEM_POSITION_MIN, min(config.ITEM_POSITION_MAX, number))


def _cage_row(conn, cage_id):
    row = conn.execute("SELECT * FROM cages WHERE id = ?", (cage_id,)).fetchone()
    if row is None:
        raise GameError("cage_not_found")
    if not row["unlocked"]:
        raise GameError("cage_locked")
    return dict(row)


def _placed_row(conn, placed_id):
    row = conn.execute("SELECT * FROM cage_items WHERE id = ?", (placed_id,)).fetchone()
    if row is None:
        raise GameError("placed_item_not_found")
    return dict(row)


def _placeable_spec(item_id):
    item = config.ITEMS.get(item_id) if isinstance(item_id, str) else None
    if item is None or item.get("kind") != "placeable":
        raise GameError("not_placeable")
    return item


def placed_items(conn, cage_id):
    rows = conn.execute(
        "SELECT * FROM cage_items WHERE cage_id = ? ORDER BY id", (cage_id,)
    ).fetchall()
    return [dict(row) for row in rows]


def placed_slots(conn, cage_id):
    """Return the slot names of the items placed in one cage."""
    return [
        config.ITEMS[row["item_id"]].get("slot")
        for row in placed_items(conn, cage_id)
        if row["item_id"] in config.ITEMS
    ]


def slot_count(conn, cage_id, slot):
    return sum(1 for name in placed_slots(conn, cage_id) if name == slot)


def public_placed(row):
    item = config.ITEMS.get(row["item_id"], {})
    return {
        "id": row["id"],
        "cage_id": row["cage_id"],
        "item_id": row["item_id"],
        "x": round(float(row["x"]), 1),
        "y": round(float(row["y"]), 1),
        "name": i18n.t("item." + row["item_id"] + ".name"),
        "slot": item.get("slot"),
        "icon": item.get("icon"),
        "comfort": item.get("comfort", 0),
    }


def comfort_by_cage(conn):
    """Return {cage_id: total comfort points} for every cage with items."""
    result = {}
    for row in conn.execute("SELECT cage_id, item_id FROM cage_items").fetchall():
        item = config.ITEMS.get(row["item_id"])
        if item:
            result[row["cage_id"]] = result.get(row["cage_id"], 0.0) + float(item.get("comfort", 0))
    return result


def cage_overview(conn):
    """Return every unlocked cage with its placed items and hamster ids."""
    overview = []
    for row in conn.execute("SELECT * FROM cages WHERE unlocked = 1 ORDER BY id").fetchall():
        cage = dict(row)
        items = placed_items(conn, cage["id"])
        hamster_ids = [
            hamster["id"]
            for hamster in conn.execute(
                "SELECT id FROM hamsters WHERE cage_id = ? ORDER BY id", (cage["id"],)
            ).fetchall()
        ]
        comfort = sum(
            float(config.ITEMS.get(item["item_id"], {}).get("comfort", 0)) for item in items
        )
        overview.append({
            "id": cage["id"],
            "name": cage["name"],
            "cleanliness": round(float(cage["cleanliness"]), 1),
            "comfort": comfort,
            "items": [public_placed(item) for item in items],
            "hamster_ids": hamster_ids,
        })
    return overview


# ---------------------------------------------------------------------------
# Placement actions
# ---------------------------------------------------------------------------
def default_position(conn, cage_id, slot):
    spots = DEFAULT_POSITIONS.get(slot) or [(50, 60)]
    index = slot_count(conn, cage_id, slot) % len(spots)
    return spots[index]


def place_item(conn, cage_id, item_id, x=None, y=None):
    """Move one item from the bag into a cage at (x, y) percent."""
    cage = _cage_row(conn, cage_id)
    item = _placeable_spec(item_id)
    slot = item.get("slot")
    limit = int(config.CAGE_SLOT_LIMITS.get(slot, 0))
    if slot_count(conn, cage["id"], slot) >= limit:
        raise GameError("slot_full", slot=slot)

    if x is None or y is None:
        spot_x, spot_y = default_position(conn, cage["id"], slot)
        x = spot_x if x is None else x
        y = spot_y if y is None else y
    px, py = clamp_position(x), clamp_position(y)

    if inventory_quantity(conn, item_id) < 1:
        raise GameError("no_item", item_id=item_id)
    take_item(conn, item_id, 1)
    cursor = conn.execute(
        "INSERT INTO cage_items (cage_id, item_id, x, y) VALUES (?, ?, ?, ?)",
        (cage["id"], item_id, px, py),
    )
    conn.commit()
    return public_placed(_placed_row(conn, cursor.lastrowid))


def move_item(conn, placed_id, x, y):
    """Save a new position for a placed item."""
    row = _placed_row(conn, placed_id)
    _cage_row(conn, row["cage_id"])
    px, py = clamp_position(x), clamp_position(y)
    conn.execute("UPDATE cage_items SET x = ?, y = ? WHERE id = ?", (px, py, row["id"]))
    conn.commit()
    return public_placed(_placed_row(conn, row["id"]))


def remove_item(conn, placed_id):
    """Put a placed item back into the bag."""
    row = _placed_row(conn, placed_id)
    cage = _cage_row(conn, row["cage_id"])
    conn.execute("DELETE FROM cage_items WHERE id = ?", (row["id"],))
    add_item(conn, row["item_id"], 1)
    conn.commit()
    return {
        "item_id": row["item_id"],
        "cage_id": cage["id"],
        "name": i18n.t("item." + row["item_id"] + ".name"),
    }
