"""Modelo de probabilidad de victoria pre-partido.

Dos modelos:
1. `elo_prob`: Elo puro, mezcla 50/50 del Elo general y el de superficie.
2. `WinModel`: regresión logística sobre diferencias de Elo (general, superficie,
   interacción con partidos a 5 sets), experiencia y ranking ATP/WTA.

Para evitar sesgo, cada partido se ve desde la perspectiva de un "jugador 1"
elegido de forma determinística (no siempre el ganador).
"""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from .elo import expected

FEATURES = ["d_elo", "d_selo", "d_elo_bo5", "d_log_n", "d_log_ns", "d_log_rank"]
RANK_FILL = 1500.0


def _flip_mask(df: pd.DataFrame) -> np.ndarray:
    """True => jugador 1 es el perdedor. Determinístico (hash del partido)."""
    keys = (df["tour"] + df["date"] + df["winner"] + df["loser"]).to_numpy()
    return np.array([hashlib.md5(k.encode()).digest()[0] & 1 for k in keys], dtype=bool)


def to_player_view(df: pd.DataFrame) -> pd.DataFrame:
    """Convierte partidos (ganador/perdedor) a filas jugador1/jugador2 con y = ganó p1."""
    flip = _flip_mask(df)
    out = pd.DataFrame(index=df.index)
    for col in ["tour", "date", "year", "seq", "surface", "best_of", "comment", "tournament", "round", "series"]:
        if col in df:
            out[col] = df[col].to_numpy()
    pairs = {
        "player": ("winner", "loser"), "elo": ("w_elo", "l_elo"), "selo": ("w_selo", "l_selo"),
        "n": ("w_n", "l_n"), "ns": ("w_ns", "l_ns"), "rank": ("w_rank", "l_rank"),
        "odds_ps": ("odds_ps_w", "odds_ps_l"), "odds_b365": ("odds_b365_w", "odds_b365_l"),
        "odds_max": ("odds_max_w", "odds_max_l"), "odds_avg": ("odds_avg_w", "odds_avg_l"),
        "odds_bfe": ("odds_bfe_w", "odds_bfe_l"),
    }
    for name, (wc, lc) in pairs.items():
        if wc not in df:
            continue
        w, l = df[wc].to_numpy(), df[lc].to_numpy()
        out[f"{name}1"] = np.where(flip, l, w)
        out[f"{name}2"] = np.where(flip, w, l)
    out["y"] = (~flip).astype(int)
    return add_features(out)


def add_features(v: pd.DataFrame) -> pd.DataFrame:
    v = v.copy()
    v["d_elo"] = (v["elo1"] - v["elo2"]) / 400.0
    v["d_selo"] = (v["selo1"] - v["selo2"]) / 400.0
    bo5 = (pd.to_numeric(v.get("best_of", 3), errors="coerce").fillna(3) == 5).astype(float)
    v["d_elo_bo5"] = v["d_elo"] * bo5
    v["d_log_n"] = np.log1p(v["n1"]) - np.log1p(v["n2"])
    v["d_log_ns"] = np.log1p(v["ns1"]) - np.log1p(v["ns2"])
    r1 = pd.to_numeric(v["rank1"], errors="coerce").fillna(RANK_FILL).clip(lower=1)
    r2 = pd.to_numeric(v["rank2"], errors="coerce").fillna(RANK_FILL).clip(lower=1)
    v["d_log_rank"] = np.log(r2) - np.log(r1)  # positivo si p1 tiene mejor ranking
    v["p_elo"] = elo_prob(v["elo1"], v["elo2"], v["selo1"], v["selo2"])
    return v


def elo_prob(elo1, elo2, selo1, selo2, w_surface: float = 0.5):
    r1 = (1 - w_surface) * np.asarray(elo1) + w_surface * np.asarray(selo1)
    r2 = (1 - w_surface) * np.asarray(elo2) + w_surface * np.asarray(selo2)
    return expected(r1, r2)


class WinModel:
    def __init__(self):
        self.clf = LogisticRegression(fit_intercept=False, max_iter=1000)

    def fit(self, v: pd.DataFrame) -> "WinModel":
        # Simetrizamos: cada partido aparece desde ambos lados (sin intercepto => P(a,b)=1-P(b,a))
        X = v[FEATURES].to_numpy()
        y = v["y"].to_numpy()
        self.clf.fit(np.vstack([X, -X]), np.concatenate([y, 1 - y]))
        return self

    def predict(self, v: pd.DataFrame) -> np.ndarray:
        return self.clf.predict_proba(v[FEATURES].to_numpy())[:, 1]

    @property
    def coefficients(self) -> dict[str, float]:
        return {f: round(float(c), 3) for f, c in zip(FEATURES, self.clf.coef_[0])}
