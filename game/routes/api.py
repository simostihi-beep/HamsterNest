"""JSON API. Every endpoint validates input and calls the logic layer."""

from flask import Blueprint, jsonify, request

from .. import db, i18n
from ..logic import cages, shop
from ..logic import hamsters as logic
from ..logic.errors import GameError

bp = Blueprint("api", __name__, url_prefix="/api")


def _json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise GameError("bad_request")
    return data


@bp.get("/state")
def get_state():
    return jsonify(logic.get_state(db.get_db()))


@bp.post("/adopt")
def adopt():
    data = _json_body()
    if "slot" not in data:
        raise GameError("bad_request")
    conn = db.get_db()
    result = logic.adopt(conn, data["slot"])
    result["message"] = i18n.t("adopt.success", name=result["hamster"]["name"])
    result["state"] = logic.get_state(conn)
    return jsonify(result)


@bp.post("/hamsters/<int:hamster_id>/care")
def care(hamster_id):
    data = _json_body()
    action = data.get("action")
    if not isinstance(action, str):
        raise GameError("bad_request")
    conn = db.get_db()
    result = logic.care(conn, hamster_id, action, data.get("item_id"))
    result["state"] = logic.get_state(conn)
    return jsonify(result)


@bp.patch("/hamsters/<int:hamster_id>")
def rename(hamster_id):
    data = _json_body()
    conn = db.get_db()
    result = logic.rename(conn, hamster_id, data.get("name"))
    result["message"] = i18n.t("hamster.renamed")
    result["state"] = logic.get_state(conn)
    return jsonify(result)


@bp.post("/dev/time-scale")
def dev_time_scale():
    data = _json_body()
    if "scale" not in data:
        raise GameError("invalid_scale")
    conn = db.get_db()
    scale = logic.set_time_scale(conn, data["scale"])
    return jsonify({
        "time_scale": scale,
        "message": i18n.t("dev.time_scale_saved", scale=scale),
        "state": logic.get_state(conn),
    })


# ---------------------------------------------------------------------------
# Shop and daily gift
# ---------------------------------------------------------------------------
@bp.post("/shop/buy")
def shop_buy():
    data = _json_body()
    conn = db.get_db()
    result = shop.buy(conn, data.get("item_id"), data.get("quantity", 1))
    result["state"] = logic.get_state(conn)
    return jsonify(result)


@bp.post("/daily-bonus")
def daily_bonus():
    conn = db.get_db()
    result = shop.claim_daily_bonus(conn)
    result["state"] = logic.get_state(conn)
    return jsonify(result)


# ---------------------------------------------------------------------------
# Cage items
# ---------------------------------------------------------------------------
@bp.post("/cages/<int:cage_id>/items")
def cage_place(cage_id):
    data = _json_body()
    conn = db.get_db()
    placed = cages.place_item(conn, cage_id, data.get("item_id"), data.get("x"), data.get("y"))
    return jsonify({
        "placed": placed,
        "message": i18n.t("cage.placed", name=placed["name"]),
        "state": logic.get_state(conn),
    })


@bp.patch("/cage-items/<int:placed_id>")
def cage_move(placed_id):
    data = _json_body()
    if "x" not in data or "y" not in data:
        raise GameError("bad_request")
    conn = db.get_db()
    placed = cages.move_item(conn, placed_id, data["x"], data["y"])
    return jsonify({
        "placed": placed,
        "message": i18n.t("cage.saved"),
        "state": logic.get_state(conn),
    })


@bp.delete("/cage-items/<int:placed_id>")
def cage_remove(placed_id):
    conn = db.get_db()
    result = cages.remove_item(conn, placed_id)
    return jsonify({
        "item_id": result["item_id"],
        "message": i18n.t("cage.removed", name=result["name"]),
        "state": logic.get_state(conn),
    })
