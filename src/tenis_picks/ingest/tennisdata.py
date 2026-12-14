"""Normaliza los CSV de tennis-data.co.uk a la tabla `matches`."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import RAW_DIR

ROUND_ORDER = {
    "0th Round": 0, "1st Round": 1, "2nd Round": 2, "3rd Round": 3, "4th Round": 4,
    "Round Robin": 4, "Quarterfinals": 5, "Semifinals": 6, "The Final": 7,
}

COLUMN_MAP = {
    "Location": "location", "Tournament": "tournament", "Series": "series", "Tier": "series",
    "Court": "court", "Surface": "surface", "Round": "round", "Best of": "best_of",
    "Winner": "winner", "Loser": "loser", "WRank": "w_rank", "LRank": "l_rank",
    "WPts": "w_pts", "LPts": "l_pts", "Wsets": "w_sets", "Lsets": "l_sets", "Comment": "comment",
    "PSW": "odds_ps_w", "PSL": "odds_ps_l", "B365W": "odds_b365_w", "B365L": "odds_b365_l",
    "BFEW": "odds_bfe_w", "BFEL": "odds_bfe_l",
    "MaxW": "odds_max_w", "MaxL": "odds_max_l", "AvgW": "odds_avg_w", "AvgL": "odds_avg_l",
}
NUMERIC = ["best_of", "w_rank", "l_rank", "w_pts", "l_pts", "w_sets", "l_sets",
           "odds_ps_w", "odds_ps_l", "odds_b365_w", "odds_b365_l",
           "odds_max_w", "odds_max_l", "odds_avg_w", "odds_avg_l", "odds_bfe_w", "odds_bfe_l"]
OUT_COLS = ["tour", "date", "year", "tournament", "location", "series", "court", "surface", "round",
            "best_of", "winner", "loser", "w_rank", "l_rank", "w_pts", "l_pts", "w_sets", "l_sets",
            "comment", "odds_ps_w", "odds_ps_l", "odds_b365_w", "odds_b365_l",
            "odds_max_w", "odds_max_l", "odds_avg_w", "odds_avg_l", "odds_bfe_w", "odds_bfe_l"]


def normalize_name(name: object) -> str:
    """'Del Potro J. M. ' -> 'Del Potro J.M.'"""
    s = re.sub(r"\s+", " ", str(name)).strip()
    s = re.sub(r"\.\s+(?=[A-Z]\.)", ".", s)
    return s


def normalize_frame(raw: pd.DataFrame, tour: str) -> pd.DataFrame:
    df = raw.rename(columns={c: COLUMN_MAP[c] for c in raw.columns if c in COLUMN_MAP})
    df = df.loc[:, ~df.columns.duplicated()]
    for col in OUT_COLS:
        if col not in df.columns:
            df[col] = np.nan
    df = df.dropna(subset=["winner", "loser"])
    df["date"] = pd.to_datetime(raw.loc[df.index, "Date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df["year"] = df["date"].dt.year.astype(int)
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    df["tour"] = tour
    df["winner"] = df["winner"].map(normalize_name)
    df["loser"] = df["loser"].map(normalize_name)
    df["surface"] = df["surface"].astype(str).str.strip().str.title()
    df["comment"] = df["comment"].fillna("Completed").astype(str).str.strip()
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in [c for c in OUT_COLS if c.startswith("odds_")]:
        df.loc[df[col] <= 1.0, col] = np.nan  # cuotas inválidas
    return df[OUT_COLS]


def assign_sequence(df: pd.DataFrame) -> pd.DataFrame:
    """Orden cronológico: fecha, luego ronda dentro del torneo."""
    df = df.copy()
    df["_r"] = df["round"].map(ROUND_ORDER).fillna(3)
    df = df.sort_values(["tour", "date", "_r", "tournament"], kind="mergesort").drop(columns="_r")
    df["seq"] = df.groupby("tour").cumcount()
    return df.reset_index(drop=True)


def load_raw(raw_dir: Path = RAW_DIR / "tennisdata") -> pd.DataFrame:
    frames = []
    for path in sorted(raw_dir.glob("*_*.csv")):
        tour = path.stem.split("_")[0]
        frames.append(normalize_frame(pd.read_csv(path, low_memory=False), tour))
    if not frames:
        raise FileNotFoundError(f"No hay CSV de tennis-data en {raw_dir}. Corre `tenis-picks fetch` primero.")
    return assign_sequence(pd.concat(frames, ignore_index=True))


def ingest(con: sqlite3.Connection, raw_dir: Path = RAW_DIR / "tennisdata") -> int:
    df = load_raw(raw_dir)
    con.execute("DELETE FROM matches")
    df.to_sql("matches", con, if_exists="append", index=False)
    con.commit()
    return len(df)
