"""SQLite storage for HamsterNest: connection handling, schema and settings."""

import os
import sqlite3

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS cages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    cleanliness REAL NOT NULL DEFAULT 100,
    unlocked INTEGER NOT NULL DEFAULT 1,
    cooldowns TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS hamsters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    sex TEXT NOT NULL CHECK (sex IN ('male', 'female')),
    coat_gene TEXT NOT NULL,
    pattern_gene TEXT NOT NULL,
    coat TEXT NOT NULL,
    pattern TEXT NOT NULL,
    personality TEXT NOT NULL,
    stage TEXT NOT NULL DEFAULT 'adult' CHECK (stage IN ('baby', 'young', 'adult')),
    age_seconds REAL NOT NULL DEFAULT 0,
    hunger REAL NOT NULL DEFAULT 100,
    thirst REAL NOT NULL DEFAULT 100,
    energy REAL NOT NULL DEFAULT 100,
    hygiene REAL NOT NULL DEFAULT 100,
    morale REAL NOT NULL DEFAULT 100,
    health REAL NOT NULL DEFAULT 100,
    affection REAL NOT NULL DEFAULT 0,
    sick INTEGER NOT NULL DEFAULT 0,
    sleeping INTEGER NOT NULL DEFAULT 0,
    sleep_remaining REAL NOT NULL DEFAULT 0,
    cooldowns TEXT NOT NULL DEFAULT '{}',
    cage_id INTEGER REFERENCES cages(id),
    hat TEXT,
    accessory TEXT,
    parent_a INTEGER REFERENCES hamsters(id),
    parent_b INTEGER REFERENCES hamsters(id),
    adopted_at REAL NOT NULL,
    last_update REAL NOT NULL,
    last_action TEXT,
    last_action_at REAL
);

CREATE INDEX IF NOT EXISTS idx_hamsters_cage ON hamsters(cage_id);

CREATE TABLE IF NOT EXISTS shelter (
    slot INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    sex TEXT NOT NULL CHECK (sex IN ('male', 'female')),
    coat_gene TEXT NOT NULL,
    pattern_gene TEXT NOT NULL,
    coat TEXT NOT NULL,
    pattern TEXT NOT NULL,
    personality TEXT NOT NULL,
    age_seconds REAL NOT NULL DEFAULT 0,
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS inventory (
    item_id TEXT PRIMARY KEY,
    quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0)
);

CREATE TABLE IF NOT EXISTS cage_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cage_id INTEGER NOT NULL REFERENCES cages(id) ON DELETE CASCADE,
    item_id TEXT NOT NULL,
    x REAL NOT NULL DEFAULT 50,
    y REAL NOT NULL DEFAULT 55
);

CREATE INDEX IF NOT EXISTS idx_cage_items_cage ON cage_items(cage_id);

CREATE TABLE IF NOT EXISTS quests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quest_key TEXT NOT NULL,
    period TEXT NOT NULL CHECK (period IN ('daily', 'once')),
    day TEXT NOT NULL DEFAULT '',
    progress INTEGER NOT NULL DEFAULT 0,
    target INTEGER NOT NULL,
    claimed INTEGER NOT NULL DEFAULT 0,
    UNIQUE (quest_key, day)
);

CREATE TABLE IF NOT EXISTS game_plays (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_key TEXT NOT NULL,
    day TEXT NOT NULL,
    plays INTEGER NOT NULL DEFAULT 0,
    seeds_earned INTEGER NOT NULL DEFAULT 0,
    best_score INTEGER NOT NULL DEFAULT 0,
    UNIQUE (game_key, day)
);

CREATE TABLE IF NOT EXISTS counters (
    day TEXT NOT NULL,
    key TEXT NOT NULL,
    value INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (day, key)
);
"""


def connect(path):
    """Open a connection to the SQLite database at `path`."""
    directory = os.path.dirname(os.path.abspath(path))
    if directory:
        os.makedirs(directory, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(conn):
    """Create all tables and indexes if they do not exist yet."""
    conn.executescript(SCHEMA)
    conn.commit()


def get_db():
    """Return the request-scoped database connection."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(exc=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_app(app):
    app.teardown_appcontext(close_db)


def get_setting(conn, key, default=None):
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row is not None else default


def set_setting(conn, key, value):
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, str(value)),
    )


def get_number(conn, key, default=0.0):
    raw = get_setting(conn, key)
    if raw is None:
        return float(default)
    try:
        return float(raw)
    except (TypeError, ValueError):
        return float(default)


def get_int(conn, key, default=0):
    return int(round(get_number(conn, key, default)))
