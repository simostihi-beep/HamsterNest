"""HTTP tests for the shop, daily gift and cage item endpoints."""

import config
from game import db


def test_shop_and_cage_pages_render(client):
    for path, marker in (("/shop", "Your bag"), ("/cage", "Cleanliness")):
        response = client.get(path)
        assert response.status_code == 200
        body = response.get_data(as_text=True)
        assert marker in body or "cage-stats" in body
        assert "{{" not in body


def test_nav_links_to_cage_and_shop(client):
    body = client.get("/").get_data(as_text=True)
    assert 'href="/cage"' in body
    assert 'href="/shop"' in body
    assert 'id="daily-bonus-btn"' in body


def test_buy_endpoint_updates_seeds_and_inventory(client):
    response = client.post("/api/shop/buy", json={"item_id": "soft_bedding", "quantity": 1})
    assert response.status_code == 200
    data = response.get_json()
    price = config.ITEMS["soft_bedding"]["price"]
    assert data["cost"] == price
    assert data["seeds"] == config.STARTING_SEEDS - price
    assert data["message"]
    assert data["state"]["player"]["seeds"] == config.STARTING_SEEDS - price
    assert data["state"]["inventory"]["soft_bedding"] == 1
    by_id = {entry["id"]: entry for entry in data["state"]["shop"]}
    assert by_id["soft_bedding"]["owned"] == 1


def test_buy_endpoint_errors(app, client):
    locked = client.post("/api/shop/buy", json={"item_id": "crown"})
    assert locked.status_code == 400
    assert locked.get_json()["error"]["code"] == "item_locked"
    assert locked.get_json()["error"]["message"]

    unknown = client.post("/api/shop/buy", json={"item_id": "dragon_egg"})
    assert unknown.status_code == 400
    assert unknown.get_json()["error"]["code"] == "item_not_found"

    bad_quantity = client.post("/api/shop/buy", json={"item_id": "sunflower_seeds", "quantity": 0})
    assert bad_quantity.status_code == 400
    assert bad_quantity.get_json()["error"]["code"] == "invalid_quantity"

    bad_body = client.post("/api/shop/buy", json={})
    assert bad_body.status_code == 400
    assert bad_body.get_json()["error"]["code"] == "item_not_found"

    with app.app_context():
        connection = db.get_db()
        db.set_setting(connection, "seeds", 3)
        connection.commit()
    broke = client.post("/api/shop/buy", json={"item_id": "sunflower_seeds"})
    assert broke.status_code == 400
    assert broke.get_json()["error"]["code"] == "not_enough_seeds"

    state = client.get("/api/state").get_json()
    assert state["player"]["seeds"] == 3
    assert state["inventory"].get("crown") is None
    assert state["inventory"].get("sunflower_seeds") == config.STARTING_INVENTORY["sunflower_seeds"]


def test_daily_bonus_endpoint_gives_once_per_day(client, fake_clock):
    state = client.get("/api/state").get_json()
    bonus = state["player"]["daily_bonus"]
    assert bonus["available"] is True
    assert bonus["amount"] == config.DAILY_BONUS_SEEDS

    first = client.post("/api/daily-bonus", json={})
    assert first.status_code == 200
    data = first.get_json()
    assert data["amount"] == config.DAILY_BONUS_SEEDS
    assert data["message"]
    assert data["state"]["player"]["seeds"] == config.STARTING_SEEDS + config.DAILY_BONUS_SEEDS
    assert data["state"]["player"]["daily_bonus"]["available"] is False

    second = client.post("/api/daily-bonus", json={})
    assert second.status_code == 400
    assert second.get_json()["error"]["code"] == "daily_bonus_claimed"
    assert client.get("/api/state").get_json()["player"]["seeds"] == (
        config.STARTING_SEEDS + config.DAILY_BONUS_SEEDS
    )

    fake_clock.advance(24 * 3600)
    third = client.post("/api/daily-bonus", json={})
    assert third.status_code == 200
    assert third.get_json()["state"]["player"]["seeds"] == (
        config.STARTING_SEEDS + 2 * config.DAILY_BONUS_SEEDS
    )


def test_cage_endpoints_place_move_and_pick_up(client):
    bought = client.post("/api/shop/buy", json={"item_id": "flower_pot"}).get_json()
    assert bought["state"]["inventory"]["flower_pot"] == 1

    placed_response = client.post("/api/cages/1/items", json={"item_id": "flower_pot"})
    assert placed_response.status_code == 200
    placed_data = placed_response.get_json()
    placed = placed_data["placed"]
    assert placed["item_id"] == "flower_pot"
    assert placed["cage_id"] == 1
    assert placed_data["message"]
    assert placed_data["state"]["inventory"].get("flower_pot") is None
    assert placed_data["state"]["cage_view"][0]["items"][0]["id"] == placed["id"]

    moved_response = client.patch(
        "/api/cage-items/%d" % placed["id"], json={"x": 42.5, "y": 66}
    )
    assert moved_response.status_code == 200
    moved = moved_response.get_json()
    assert moved["placed"]["x"] == 42.5
    assert moved["placed"]["y"] == 66.0
    assert moved["state"]["cage_view"][0]["items"][0]["x"] == 42.5

    pickup_response = client.delete("/api/cage-items/%d" % placed["id"])
    assert pickup_response.status_code == 200
    pickup_data = pickup_response.get_json()
    assert pickup_data["item_id"] == "flower_pot"
    assert pickup_data["message"]
    assert pickup_data["state"]["inventory"]["flower_pot"] == 1
    assert pickup_data["state"]["cage_view"][0]["items"] == []


def test_cage_endpoint_errors(client):
    missing_x = client.patch("/api/cage-items/1", json={"y": 10})
    assert missing_x.status_code == 400
    assert missing_x.get_json()["error"]["code"] == "bad_request"

    missing_item = client.patch("/api/cage-items/999", json={"x": 10, "y": 10})
    assert missing_item.status_code == 400
    assert missing_item.get_json()["error"]["code"] == "placed_item_not_found"

    no_stock = client.post("/api/cages/1/items", json={"item_id": "soft_bedding"})
    assert no_stock.status_code == 400
    assert no_stock.get_json()["error"]["code"] == "no_item"

    not_placeable = client.post("/api/cages/1/items", json={"item_id": "sunflower_seeds"})
    assert not_placeable.status_code == 400
    assert not_placeable.get_json()["error"]["code"] == "not_placeable"

    bad_cage = client.post("/api/cages/99/items", json={"item_id": "soft_bedding"})
    assert bad_cage.status_code == 400
    assert bad_cage.get_json()["error"]["code"] == "cage_not_found"

    bad_position = client.post(
        "/api/cages/1/items", json={"item_id": "sunflower_seeds", "x": "left", "y": 10}
    )
    assert bad_position.status_code == 400
    assert bad_position.get_json()["error"]["code"] in {"not_placeable", "bad_position"}

    client.post("/api/shop/buy", json={"item_id": "soft_bedding"})
    bad_coord = client.post(
        "/api/cages/1/items", json={"item_id": "soft_bedding", "x": "left", "y": 10}
    )
    assert bad_coord.status_code == 400
    assert bad_coord.get_json()["error"]["code"] == "bad_position"
    state = client.get("/api/state").get_json()
    assert state["inventory"].get("soft_bedding") == 1
