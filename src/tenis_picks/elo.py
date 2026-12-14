"""Elo general y por superficie.

Fórmula estilo FiveThirtyEight: K decrece con la experiencia del jugador,
K = 250 / (partidos + 5) ** 0.4, así los jugadores nuevos se ajustan rápido y los
veteranos son estables. Cada partido guarda los ratings ANTES de jugarse, para que el
modelo y el backtest nunca vean información del futuro.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

INITIAL = 1500.0
# Partidos no jugados (walkover, cancelado, etc.; tennis-data trae algunas erratas como "Walkoer")
VOID_PATTERN = r"walk|cancel|sched|award"
SURFACE_MAP = {"Carpet": "Hard"}  # carpet desapareció en 2009; se parece a pista dura indoor


def expected(r_a: float, r_b: float) -> float:
    return 1.0 / (1.0 + 10.0 ** ((r_b - r_a) / 400.0))


def k_factor(n_matches: int) -> float:
    return 250.0 / (n_matches + 5) ** 0.4


def norm_surface(surface: object) -> str:
    s = str(surface).strip().title()
    return SURFACE_MAP.get(s, s)


@dataclass
class EloState:
    overall: dict[str, float] = field(default_factory=lambda: defaultdict(lambda: INITIAL))
    n_overall: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    surface: dict[tuple[str, str], float] = field(default_factory=lambda: defaultdict(lambda: INITIAL))
    n_surface: dict[tuple[str, str], int] = field(default_factory=lambda: defaultdict(int))
    last_date: dict[str, str] = field(default_factory=dict)

    def snapshot(self, player: str, surface: str) -> dict[str, float]:
        s = norm_surface(surface)
        return {
            "elo": self.overall[player],
            "selo": self.surface[(player, s)],
            "n": self.n_overall[player],
            "ns": self.n_surface[(player, s)],
        }

    def update(self, winner: str, loser: str, surface: str, date: str | None = None) -> None:
        s = norm_surface(surface)
        for table, counts, kw, kl in (
            (self.overall, self.n_overall, winner, loser),
            (self.surface, self.n_surface, (winner, s), (loser, s)),
        ):
            e_w = expected(table[kw], table[kl])
            table[kw] += k_factor(counts[kw]) * (1.0 - e_w)
            table[kl] -= k_factor(counts[kl]) * (1.0 - e_w)
            counts[kw] += 1
            counts[kl] += 1
        if date:
            self.last_date[winner] = date
            self.last_date[loser] = date


def run_elo(matches: pd.DataFrame) -> tuple[pd.DataFrame, EloState]:
    """Recorre los partidos de UN tour en orden `seq` y agrega ratings pre-partido.

    Columnas nuevas: w_elo, l_elo, w_selo, l_selo, w_n, l_n, w_ns, l_ns.
    Los walkovers no actualizan el Elo (no se jugó).
    """
    df = matches.sort_values("seq").reset_index(drop=True)
    state = EloState()
    out = np.empty((len(df), 8))
    walkover = df["comment"].fillna("").str.contains(VOID_PATTERN, case=False).to_numpy()
    for i, (w, l, surf, date) in enumerate(df[["winner", "loser", "surface", "date"]].itertuples(index=False)):
        sw, sl = state.snapshot(w, surf), state.snapshot(l, surf)
        out[i] = (sw["elo"], sl["elo"], sw["selo"], sl["selo"], sw["n"], sl["n"], sw["ns"], sl["ns"])
        if not walkover[i]:
            state.update(w, l, surf, date)
    cols = ["w_elo", "l_elo", "w_selo", "l_selo", "w_n", "l_n", "w_ns", "l_ns"]
    return pd.concat([df, pd.DataFrame(out, columns=cols)], axis=1), state


def ratings_table(state: EloState) -> pd.DataFrame:
    rows = []
    for player, elo in state.overall.items():
        row = {"player": player, "elo": elo, "matches": state.n_overall[player],
               "last_match": state.last_date.get(player)}
        for s in ("Hard", "Clay", "Grass"):
            row[f"elo_{s.lower()}"] = state.surface[(player, s)] if (player, s) in state.surface else np.nan
        rows.append(row)
    return pd.DataFrame(rows).sort_values("elo", ascending=False).reset_index(drop=True)
