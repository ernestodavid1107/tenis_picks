"""Datos sintéticos con el mismo formato que tennis-data.co.uk (solo para pruebas)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

SURFACES = ["Hard", "Clay", "Grass"]


def make_synthetic(tour: str, years: range, n_players: int = 60, per_year: int = 600, seed: int = 0) -> dict[int, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    skill = rng.normal(0, 1, n_players)
    surf_adj = rng.normal(0, 0.3, (n_players, 3))
    names = [f"Player{i:02d} {chr(65 + i % 26)}." for i in range(n_players)]
    out = {}
    for y in years:
        rows = []
        dates = pd.date_range(f"{y}-01-05", f"{y}-11-20", periods=per_year)
        for d in dates:
            a, b = rng.choice(n_players, 2, replace=False)
            s = rng.integers(0, 3)
            diff = skill[a] - skill[b] + surf_adj[a, s] - surf_adj[b, s]
            p = 1 / (1 + np.exp(-1.2 * diff))
            w, l = (a, b) if rng.random() < p else (b, a)
            pw = p if w == a else 1 - p
            margin = 1.05
            rows.append({
                "Date": d, "Location": "X", "Tournament": f"T{d.month}", "Series": "ATP250", "Court": "Outdoor",
                "Surface": SURFACES[s], "Round": "1st Round", "Best of": 3,
                "Winner": names[w], "Loser": names[l], "WRank": 1 + np.argsort(-skill).tolist().index(w),
                "LRank": 1 + np.argsort(-skill).tolist().index(l), "Wsets": 2, "Lsets": 0, "Comment": "Completed",
                "PSW": round(1 / (pw * 1.02), 2), "PSL": round(1 / ((1 - pw) * 1.02), 2),
                "AvgW": round(1 / (pw * margin), 2), "AvgL": round(1 / ((1 - pw) * margin), 2),
                "MaxW": round(1 / (pw * 1.01), 2), "MaxL": round(1 / ((1 - pw) * 1.01), 2),
            })
        out[y] = pd.DataFrame(rows)
    return out


@pytest.fixture()
def data_env(tmp_path, monkeypatch):
    raw = tmp_path / "raw" / "tennisdata"
    raw.mkdir(parents=True)
    for tour, seed in (("atp", 1), ("wta", 2)):
        for y, df in make_synthetic(tour, range(2010, 2018), seed=seed).items():
            df.to_csv(raw / f"{tour}_{y}.csv", index=False)
    return tmp_path
