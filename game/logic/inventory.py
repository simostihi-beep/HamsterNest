"""Inventory helpers shared by care, shop and cage logic."""

import config
from .errors import GameError


def inventory_map(conn):
    result = {}
    for row in conn.execute("SELECT item_id, quantity FROM inventory ORDER BY item_id").fetchall():
        if row["quantity"] > 0 and row["item_id"] in config.ITEMS:
            result[row["item_id"]] = int(row["quantity"])
    return result


def inventory_quantity(conn, item_id):
    row = conn.execute(
        "SELECT quantity FROM inventory WHERE item_id = ?", (item_id,)
    ).fetchone()
    return int(row["quantity"]) if row is not None else 0


def add_item(conn, item_id, quantity):
    if item_id not in config.ITEMS or quantity <= 0:
        return
    conn.execute(
        "INSERT INTO inventory (item_id, quantity) VALUES (?, ?) "
        "ON CONFLICT(item_id) DO UPDATE SET quantity = quantity + excluded.quantity",
        (item_id, int(quantity)),
    )


def take_item(conn, item_id, quantity=1):
    """Remove items from the inventory. Raises GameError when there are too few."""
    cursor = conn.execute(
        "UPDATE inventory SET quantity = quantity - ? WHERE item_id = ? AND quantity >= ?",
        (int(quantity), item_id, int(quantity)),
    )
    if cursor.rowcount == 0:
        raise GameError("no_item", item_id=item_id)
