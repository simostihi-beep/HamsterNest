"""Shared pytest fixtures: temporary database and a controllable clock."""

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import game.db as db
from game.logic import clock


class FakeClock:
    """A clock that only moves when a test tells it to."""

    def __init__(self, start=1_700_000_000.0):
        self.now = float(start)

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += float(seconds)
        return self.now


@pytest.fixture
def fake_clock(monkeypatch):
    fake = FakeClock()
    monkeypatch.setattr(clock, "real_now", fake)
    return fake


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")


@pytest.fixture
def conn(db_path):
    connection = db.connect(db_path)
    db.init_db(connection)
    yield connection
    connection.close()


@pytest.fixture
def game(conn, fake_clock):
    """A bootstrapped game database with a fixed clock and seeded shelter."""
    import random

    from game.logic import hamsters as logic

    logic.bootstrap_game(conn, rng=random.Random(1234))
    return conn


@pytest.fixture
def app(db_path, fake_clock):
    """Flask app with its own temporary database and a fake clock."""
    from game import create_app

    application = create_app({"TESTING": True, "DATABASE": db_path})
    yield application


@pytest.fixture
def client(app):
    return app.test_client()
