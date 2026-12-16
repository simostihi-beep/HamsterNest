# HamsterNest

A cosy, local web game about adopting and raising hamsters. All names, art,
text and items are original. The game runs offline on your own computer with
no account and no external services.

**Stack:** Python 3, Flask, SQLite, plain HTML/CSS/JavaScript (no build step).
All hamster art is drawn with inline SVG and CSS.

## Run the game

```bash
pip install -r requirements.txt
python app.py
```

Open the address that `app.py` prints, by default
<http://127.0.0.1:5000>. If that port is busy, the app tries the next port in
`PORT_CANDIDATES` (see `config.py`). You can also force a port:

```bash
PORT=8080 python app.py
```

The database is created on first start at `instance/hamsternest.db`.
Delete that file to start a fresh game.

## How to play (Phase 1)

- **Home** – the shelter shows three random hamsters. Your first adoption is
  free. Later adoptions cost seeds and need a free space in a cage (each cage
  holds 2 hamsters).
- **My Hamsters** – every hamster has six stats (hunger, thirst, energy,
  hygiene, morale, health) shown as bars. Care actions:
  - *Give item* – food and care items from your bag (for example sunflower
    seeds, carrot crunch, medicine).
  - *Refill water* – free, restores thirst.
  - *Pet* – raises morale and affection.
  - *Play* – costs energy, raises morale and affection.
  - *Let sleep* – the hamster sleeps for 3 game hours and recovers energy.
    Other actions wait until it wakes up.
  - *Clean cage* – resets cage cleanliness and raises hygiene.
  - *Rename* – give your hamster a new name.
- **Time** – stats decay in real time. The server computes every change from
  the last update timestamp, so hamsters keep living while the game is
  closed. The offline decay is capped at 48 hours. Hamsters can get sick when
  health is low, but they never die.
- **Developer settings** – open the panel in the footer and set the time speed
  (x1, x10, x60, x600). This speeds up decay, sleep, cooldowns and growth for
  testing. Set `DEV_MODE = False` in `config.py` to hide the panel.

## Project structure

```
HamsterNest/
├── app.py                  # Entry point: starts the local server
├── config.py               # ALL game rules and balance values
├── requirements.txt
├── strings/
│   └── en.json             # ALL player-facing text (add fr.json later)
├── game/
│   ├── __init__.py         # Flask app factory
│   ├── db.py               # SQLite schema, connection and settings helpers
│   ├── i18n.py             # String loader and {placeholder} formatter
│   ├── logic/              # Game rules (no HTTP code)
│   │   ├── clock.py        # Wall clock (replaced by tests)
│   │   ├── errors.py       # GameError for broken rules
│   │   ├── genetics.py     # Dominant/recessive genes for coat and pattern
│   │   ├── stats.py        # Stat decay, sleep, health, sickness, growth
│   │   └── hamsters.py     # Shelter, adoption, care, tick, state snapshot
│   ├── routes/             # HTTP layer (thin)
│   │   ├── pages.py        # HTML pages
│   │   └── api.py          # JSON API under /api
│   ├── templates/          # Jinja templates (base, home, hamsters)
│   └── static/
│       ├── css/style.css   # Cosy rounded responsive styles + animations
│       ├── js/i18n.js      # Browser string helper
│       ├── js/hamster.js   # Original SVG hamster artwork
│       ├── js/app.js       # Page logic, polling, care actions
│       └── img/            # favicon.svg, hamster-hero.svg
└── tests/                  # pytest tests
    ├── conftest.py         # Temporary database and fake clock fixtures
    ├── test_foundation.py  # Schema, strings, genetics
    ├── test_stats_engine.py# Decay, sleep, health, sickness, growth
    ├── test_adoption.py    # Shelter and adoption rules
    ├── test_time.py        # Real-time tick, offline cap, time scale
    ├── test_care.py        # Care actions and inventory
    └── test_api.py         # Pages and JSON endpoints
```

## Database schema

SQLite tables (created by `game/db.py`):

| Table | Purpose |
| --- | --- |
| `settings` | Key/value store: seeds, player level, XP, time scale, `last_tick`. |
| `cages` | Cages with cleanliness, unlock flag and action cooldowns (JSON). |
| `hamsters` | Owned hamsters: identity, genes, visible traits, stage, age, six stats, affection, sickness, sleep, cooldowns, cage, hat/accessory, parents, timestamps. |
| `shelter` | The three current shelter offers (slot 1-3). |
| `inventory` | Item id to quantity. A CHECK rule blocks negative amounts. |
| `cage_items` | Placed cage items with x/y position (used from Phase 2). |
| `quests` | Quest progress and claimed state (used from Phase 3). |
| `game_plays` | Daily plays and rewards per mini-game (used from Phase 3). |
| `counters` | Daily counters for quest progress (used from Phase 3). |

## Rules and balance

Every number lives in `config.py`: decay rates, sleep, health, sickness,
cooldowns, adoption cost, starting seeds and inventory, cage capacity, growth
stage length, personalities, genetics (dominance order and phenotypes) and
the item catalogue. The server validates every action: no negative balances,
no double rewards, no care actions on sleeping hamsters, and cooldowns are
checked on the server.

## Strings and translations

All text is in `strings/en.json` as flat `key: value` entries with
`{placeholder}` slots. The server formats keys through `game/i18n.py` and the
browser through `static/js/i18n.js`. To add French, copy the file to
`strings/fr.json`, translate the values, and add `"fr"` to
`SUPPORTED_LANGUAGES` in `config.py`.

## Tests

```bash
python -m pytest
```

The tests use a temporary SQLite database and a fake clock, so they never
touch your save file or real time.

## Roadmap

- **Phase 1 (done):** project setup, database, adoption, stats, care actions.
- **Phase 2:** shop, inventory, cage editor, currency.
- **Phase 3:** quests, levels, mini-games.
- **Phase 4:** growth, breeding, genetics, dress-up.
- **Phase 5:** polish, full test pass, README.
