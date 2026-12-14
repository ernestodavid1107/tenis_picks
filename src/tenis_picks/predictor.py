"""Predicción para partidos futuros con el estado actual del Elo y el modelo entrenado con todo el histórico."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

import pandas as pd

from .backtest import BURN_IN_YEARS
from .elo import VOID_PATTERN, EloState, run_elo
from .model import WinModel, add_features, to_player_view
from .report import load_matches


def kelly_stake(p: float, odds: float, fraction: float = 0.25, cap: float = 0.05) -> float:
    if odds <= 1:
        return 0.0
    return max(0.0, min(fraction * (p * odds - 1) / (odds - 1), cap))


@dataclass
class Predictor:
    tour: str
    state: EloState
    model: WinModel
    last_rank: dict[str, float]

    @classmethod
    def build(cls, con: sqlite3.Connection, tour: str) -> "Predictor":
        matches = load_matches(con, tour)
        rated, state = run_elo(matches)
        v = to_player_view(rated)
        v = v[(v["year"] >= v["year"].min() + BURN_IN_YEARS) & ~v["comment"].str.contains(VOID_PATTERN, case=False, na=False)]
        model = WinModel().fit(v)
        ranks = pd.concat([
            matches[["seq", "winner", "w_rank"]].set_axis(["seq", "player", "rank"], axis=1),
            matches[["seq", "loser", "l_rank"]].set_axis(["seq", "player", "rank"], axis=1),
        ]).sort_values("seq").dropna().groupby("player")["rank"].last()
        return cls(tour, state, model, ranks.to_dict())

    def players(self, query: str = "") -> list[str]:
        q = query.lower()
        return sorted(p for p in self.state.overall if q in p.lower())

    def predict(self, p1: str, p2: str, surface: str, best_of: int = 3) -> dict:
        for p in (p1, p2):
            if p not in self.state.overall:
                raise KeyError(f"Jugador desconocido: {p!r}. Usa el formato de tennis-data, p. ej. 'Alcaraz C.'")
        s1, s2 = self.state.snapshot(p1, surface), self.state.snapshot(p2, surface)
        row = pd.DataFrame([{
            "elo1": s1["elo"], "elo2": s2["elo"], "selo1": s1["selo"], "selo2": s2["selo"],
            "n1": s1["n"], "n2": s2["n"], "ns1": s1["ns"], "ns2": s2["ns"], "best_of": best_of,
            "rank1": self.last_rank.get(p1), "rank2": self.last_rank.get(p2),
        }])
        row = add_features(row)
        return {
            "player1": p1, "player2": p2, "surface": surface, "best_of": best_of,
            "p1_win": float(self.model.predict(row)[0]), "p1_win_elo": float(row["p_elo"].iloc[0]),
            "player1_stats": {**s1, "rank": self.last_rank.get(p1)},
            "player2_stats": {**s2, "rank": self.last_rank.get(p2)},
        }
