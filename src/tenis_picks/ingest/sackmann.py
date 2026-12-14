"""Carga los CSV de Jeff Sackmann a la tabla `sackmann_matches` (estadísticas de saque, etc.).

Licencia de los datos: CC BY-NC-SA 4.0 (https://github.com/JeffSackmann/tennis_atp).
Solo uso no comercial y con atribución a Jeff Sackmann / Tennis Abstract. No redistribuir
los datos en un repositorio público ni usarlos en un producto de pago.

En la Fase 1 el Elo se calcula con tennis-data (mismos nombres que las cuotas); esta tabla
queda lista para las fases siguientes (modelo de puntos de saque/resto).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import RAW_DIR


def ingest(con: sqlite3.Connection, raw_dir: Path = RAW_DIR / "sackmann") -> int:
    frames = []
    for path in sorted(raw_dir.glob("*_matches_*.csv")):
        df = pd.read_csv(path, low_memory=False)
        df.insert(0, "tour", path.stem.split("_")[0])
        frames.append(df)
    if not frames:
        return 0
    df = pd.concat(frames, ignore_index=True)
    df.to_sql("sackmann_matches", con, if_exists="replace", index=False)
    con.commit()
    return len(df)


SACK_ROUND_ORDER = {"Q1": 0, "Q2": 0, "Q3": 0, "ER": 0, "R128": 1, "R64": 2, "R32": 3, "R16": 4,
                    "RR": 4, "QF": 5, "SF": 6, "BR": 6, "F": 7}


def to_matches(con: sqlite3.Connection, tour: str) -> pd.DataFrame:
    """Convierte `sackmann_matches` al mismo esquema que `matches` (sin cuotas).

    Sirve para medir el modelo con más historia y estadísticas. Las fechas son el inicio
    del torneo, así que el orden dentro de un torneo sale de la ronda y match_num.
    """
    df = pd.read_sql("SELECT * FROM sackmann_matches WHERE tour = ?", con, params=(tour,))
    score = df["score"].fillna("").astype(str)
    out = pd.DataFrame({
        "tour": tour,
        "date": pd.to_datetime(df["tourney_date"].astype("Int64").astype(str), format="%Y%m%d", errors="coerce"),
        "tournament": df["tourney_name"], "series": df["tourney_level"], "surface": df["surface"].fillna("Hard"),
        "round": df["round"], "best_of": df["best_of"],
        "winner": df["winner_name"], "loser": df["loser_name"],
        "w_rank": df["winner_rank"], "l_rank": df["loser_rank"],
        "w_pts": df["winner_rank_points"], "l_pts": df["loser_rank_points"],
        "comment": np.select([score.str.contains("W/O|Walkover", case=False), score.str.contains("RET|Def", case=False)],
                             ["Walkover", "Retired"], "Completed"),
        "_r": df["round"].map(SACK_ROUND_ORDER).fillna(3), "_m": df["match_num"],
    }).dropna(subset=["date", "winner", "loser"])
    out = out.sort_values(["date", "tournament", "_r", "_m"], kind="mergesort").drop(columns=["_r", "_m"])
    out["year"] = out["date"].dt.year
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    out["seq"] = range(len(out))
    for c in ["odds_ps_w", "odds_ps_l", "odds_b365_w", "odds_b365_l", "odds_max_w", "odds_max_l",
              "odds_avg_w", "odds_avg_l", "odds_bfe_w", "odds_bfe_l"]:
        out[c] = np.nan
    return out.reset_index(drop=True)
