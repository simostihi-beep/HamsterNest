"""HTTP tests for the pages and the JSON API."""

import pytest

import config
from game import db


def test_pages_render(client):
    for path, marker in (("/", "HamsterNest"), ("/hamsters", "My Hamsters")):
        response = client.get(path)
        assert response.status_code == 200
        body = response.get_data(as_text=True)
        assert marker in body
        assert "{{" not in body


def test_state_endpoint(client):
    response = client.get("/api/state")
    assert response.status_code == 200
    data = response.get_json()
    assert set(data) == {"player", "hamsters", "shelter", "inventory", "items", "shop", "cage_view"}
    assert data["player"]["seeds"] == config.STARTING_SEEDS
    assert len(data["shelter"]) == config.SHELTER_OFFER_COUNT
    assert data["hamsters"] == []


def test_adopt_endpoint_free_then_paid_then_full(client):
    first = client.post("/api/adopt", json={"slot": 1})
    assert first.status_code == 200
    first_data = first.get_json()
    assert first_data["cost"] == 0
    assert first_data["seeds"] == config.STARTING_SEEDS
    assert first_data["state"]["player"]["seeds"] == config.STARTING_SEEDS
    assert len(first_data["state"]["hamsters"]) == 1
    assert first_data["message"]

    second = client.post("/api/adopt", json={"slot": 1})
    assert second.status_code == 200
    second_data = second.get_json()
    assert second_data["cost"] == config.ADOPTION_COST
    assert second_data["state"]["player"]["seeds"] == config.STARTING_SEEDS - config.ADOPTION_COST

    third = client.post("/api/adopt", json={"slot": 1})
    assert third.status_code == 400
    error = third.get_json()["error"]
    assert error["code"] == "no_space"
    assert error["message"]


def test_adopt_endpoint_validates_input(client):
    assert client.post("/api/adopt", data="not json", content_type="text/plain").status_code == 400
    assert client.post("/api/adopt", json={}).status_code == 400

    response = client.post("/api/adopt", json={"slot": 99})
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "shelter_empty"


def test_adopt_endpoint_never_goes_into_debt(app, client):
    client.post("/api/adopt", json={"slot": 1})
    with app.app_context():
        connection = db.get_db()
        db.set_setting(connection, "seeds", 10)
        connection.commit()

    response = client.post("/api/adopt", json={"slot": 1})
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "not_enough_seeds"

    state = client.get("/api/state").get_json()
    assert state["player"]["seeds"] == 10
    assert len(state["hamsters"]) == 1


def test_care_endpoint_feeds_and_pets(client):
    adopted = client.post("/api/adopt", json={"slot": 1}).get_json()
    hamster_id = adopted["hamster"]["id"]

    response = client.post(
        "/api/hamsters/%d/care" % hamster_id,
        json={"action": "use_item", "item_id": "sunflower_seeds"},
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["animation"] == "eating"
    assert data["message"]
    assert data["hamster"]["stats"]["hunger"] > adopted["hamster"]["stats"]["hunger"]
    assert data["state"]["inventory"]["sunflower_seeds"] == (
        config.STARTING_INVENTORY["sunflower_seeds"] - 1
    )

    pet = client.post("/api/hamsters/%d/care" % hamster_id, json={"action": "pet"})
    assert pet.status_code == 200
    assert pet.get_json()["hamster"]["affection"] > adopted["hamster"]["affection"]

    again = client.post("/api/hamsters/%d/care" % hamster_id, json={"action": "pet"})
    assert again.status_code == 400
    assert again.get_json()["error"]["code"] == "cooldown"


def test_care_endpoint_errors(client):
    adopted = client.post("/api/adopt", json={"slot": 1}).get_json()
    hamster_id = adopted["hamster"]["id"]

    missing = client.post("/api/hamsters/9999/care", json={"action": "pet"})
    assert missing.status_code == 400
    assert missing.get_json()["error"]["code"] == "hamster_not_found"

    unknown = client.post("/api/hamsters/%d/care" % hamster_id, json={"action": "dance"})
    assert unknown.status_code == 400
    assert unknown.get_json()["error"]["code"] == "unknown_action"

    bad = client.post("/api/hamsters/%d/care" % hamster_id, json={"action": 5})
    assert bad.status_code == 400
    assert bad.get_json()["error"]["code"] == "bad_request"


def test_rename_endpoint(client):
    adopted = client.post("/api/adopt", json={"slot": 1}).get_json()
    hamster_id = adopted["hamster"]["id"]

    response = client.patch("/api/hamsters/%d" % hamster_id, json={"name": "Sir Nibbles"})
    assert response.status_code == 200
    data = response.get_json()
    assert data["hamster"]["name"] == "Sir Nibbles"
    assert data["state"]["hamsters"][0]["name"] == "Sir Nibbles"

    invalid = client.patch("/api/hamsters/%d" % hamster_id, json={"name": "   "})
    assert invalid.status_code == 400
    assert invalid.get_json()["error"]["code"] == "invalid_name"


def test_time_scale_endpoint(app, client):
    response = client.post("/api/dev/time-scale", json={"scale": 60})
    assert response.status_code == 200
    data = response.get_json()
    assert data["time_scale"] == 60
    assert data["state"]["player"]["time_scale"] == 60

    bad = client.post("/api/dev/time-scale", json={"scale": 7})
    assert bad.status_code == 400
    assert bad.get_json()["error"]["code"] == "invalid_scale"
    assert client.get("/api/state").get_json()["player"]["time_scale"] == 60


def test_state_reflects_elapsed_time_through_api(app, client, fake_clock):
    adopted = client.post("/api/adopt", json={"slot": 1}).get_json()
    hamster_id = adopted["hamster"]["id"]
    with app.app_context():
        connection = db.get_db()
        connection.execute("UPDATE hamsters SET personality = 'curious' WHERE id = ?", (hamster_id,))
        connection.commit()

    fake_clock.advance(3600)
    state = client.get("/api/state").get_json()
    hamster = state["hamsters"][0]
    assert hamster["stats"]["hunger"] == pytest.approx(
        adopted["hamster"]["stats"]["hunger"] - config.DECAY_PER_HOUR["hunger"]
    )
    assert hamster["stats"]["thirst"] == pytest.approx(
        adopted["hamster"]["stats"]["thirst"] - config.DECAY_PER_HOUR["thirst"]
    )
