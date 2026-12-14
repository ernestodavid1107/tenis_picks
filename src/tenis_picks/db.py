"""Base de datos SQLite (un archivo, sin servidor). Fácil de migrar a Postgres más adelante."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS matches (
    id           INTEGER PRIMARY KEY,
    tour         TEXT NOT NULL,          -- atp | wta
    date         TEXT NOT NULL,          -- ISO yyyy-mm-dd
    year         INTEGER NOT NULL,
    seq          INTEGER NOT NULL,       -- orden cronológico global dentro del tour
    tournament   TEXT,
    location     TEXT,
    series       TEXT,                   -- ATP: Series / WTA: Tier
    court        TEXT,                   -- Indoor | Outdoor
    surface      TEXT,                   -- Hard | Clay | Grass | Carpet
    round        TEXT,
    best_of      INTEGER,
    winner       TEXT NOT NULL,
    loser        TEXT NOT NULL,
    w_rank       REAL,
    l_rank       REAL,
    w_pts        REAL,
    l_pts        REAL,
    w_sets       REAL,
    l_sets       REAL,
    comment      TEXT,                   -- Completed | Retired | Walkover | ...
    odds_ps_w    REAL, odds_ps_l    REAL,   -- Pinnacle (cierre)
    odds_b365_w  REAL, odds_b365_l  REAL,   -- Bet365
    odds_max_w   REAL, odds_max_l   REAL,   -- mejor cuota del mercado
    odds_avg_w   REAL, odds_avg_l   REAL,   -- cuota promedio del mercado
    odds_bfe_w   REAL, odds_bfe_l   REAL    -- Betfair Exchange (cierre)
);
CREATE INDEX IF NOT EXISTS ix_matches_tour_seq ON matches(tour, seq);
CREATE INDEX IF NOT EXISTS ix_matches_players ON matches(winner, loser);
"""


def connect(path: Path | str = DB_PATH) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    return con
