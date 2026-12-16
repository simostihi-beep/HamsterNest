"""JSON API. Every endpoint validates input and calls the logic layer."""

from flask import Blueprint, jsonify, request

from .. import db, i18n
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
