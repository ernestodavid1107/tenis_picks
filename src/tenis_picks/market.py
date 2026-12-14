"""Fase 2: modelo combinado con el mercado (stacking) y backtest comparable entre pasos.

La probabilidad del mercado (cuota promedio sin margen) entra como feature, junto con la
probabilidad del modelo de la Fase 1 (fuera de muestra) y las features nuevas. Es una
regresión logística simétrica sin intercepto:

    logit P(j1 gana) = a·logit(p_mercado) + b·logit(p_modelo) + c·(saque/resto) + d·(contexto)

Si a ≈ 1 y el resto ≈ 0, el modelo no aporta nada que el mercado no sepa. Se apuesta solo
cuando la probabilidad combinada da EV positivo contra la cuota disponible.
Entrenamiento walk-forward: para el año Y solo se usan años anteriores.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from .backtest import BetConfig, _metrics, devig, simulate_bets
from .serve import match_win_prob

EPS = 1e-4
PAIRS = ["id", "s", "r", "nsrv", "days_rest", "prev_ret", "tz_shift", "m14", "sets3", "h2h_w", "h2h_n", "home",
         "n_prev"]


def logit(p):
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def add_pairs(view: pd.DataFrame, rated: pd.DataFrame, flip: np.ndarray) -> pd.DataFrame:
    """Copia las columnas w_X/l_X de `rated` a X1/X2 de la vista jugador1/jugador2."""
    v = view.copy()
    for name in PAIRS:
        if f"w_{name}" not in rated:
            continue
        w = rated.loc[v.index, f"w_{name}"].to_numpy()
        l = rated.loc[v.index, f"l_{name}"].to_numpy()
        v[f"{name}1"] = np.where(flip, l, w)
        v[f"{name}2"] = np.where(flip, w, l)
    for col in ("base_spw", "total_games"):
        if col in rated:
            v[col] = rated.loc[v.index, col].to_numpy()
    return v


def stack_features(v: pd.DataFrame) -> pd.DataFrame:
    v = v.copy()
    v["p_mkt"] = devig(v["odds_avg1"].to_numpy(float), v["odds_avg2"].to_numpy(float))
    v["x_mkt"] = logit(v["p_mkt"])
    v["x_mod"] = logit(v["p_model"])
    if "s1" in v:
        bo = pd.to_numeric(v["best_of"], errors="coerce").fillna(3).to_numpy()
        pa = np.clip(v["base_spw"] + v["s1"] - v["r2"], 0.3, 0.9).to_numpy()
        pb = np.clip(v["base_spw"] + v["s2"] - v["r1"], 0.3, 0.9).to_numpy()
        p = np.where(bo == 5, match_win_prob(pa, pb, 5), match_win_prob(pa, pb, 3))
        v["p_pts"] = p
        v["x_pts"] = logit(p)
        # Poca historia de saque => el rating vale menos (interacción con experiencia)
        low = ((v["nsrv1"] < 30) | (v["nsrv2"] < 30)).astype(float)
        v["x_pts_low"] = v["x_pts"] * low
    if "days_rest1" in v:
        def rest(x):
            return np.log1p(np.clip(pd.to_numeric(x, errors="coerce").fillna(60), 0, 60))
        v["c_rest"] = rest(v["days_rest1"]) - rest(v["days_rest2"])
        lay1 = (pd.to_numeric(v["days_rest1"], errors="coerce").fillna(999) > 45).astype(float)
        lay2 = (pd.to_numeric(v["days_rest2"], errors="coerce").fillna(999) > 45).astype(float)
        v["c_layoff"] = lay1 - lay2
        v["c_prev_ret"] = v["prev_ret1"].astype(float) - v["prev_ret2"].astype(float)
        v["c_tz"] = np.minimum(v["tz_shift1"], 8) - np.minimum(v["tz_shift2"], 8)
        v["c_m14"] = v["m141"] - v["m142"]
        v["c_sets3"] = v["sets31"] - v["sets32"]
        v["c_h2h"] = (v["h2h_w1"] - v["h2h_w2"]) / (v["h2h_n1"] + 2)
        v["c_home"] = v["home1"] - v["home2"]
    return v


FEATURE_SETS = {
    "Mercado solo (recalibrado)": ["x_mkt"],
    "Paso 1: mercado + modelo Elo": ["x_mkt", "x_mod"],
    "Paso 2: + saque/resto (punto a punto)": ["x_mkt", "x_mod", "x_pts", "x_pts_low"],
    "Paso 3: + contexto": ["x_mkt", "x_mod", "x_pts", "x_pts_low", "c_rest", "c_layoff", "c_prev_ret", "c_tz",
                           "c_m14", "c_sets3", "c_h2h", "c_home"],
}
CONTEXT = ["c_rest", "c_layoff", "c_prev_ret", "c_tz", "c_m14", "c_sets3", "c_h2h", "c_home"]


def fit_sym(X: np.ndarray, y: np.ndarray) -> LogisticRegression:
    clf = LogisticRegression(fit_intercept=False, max_iter=2000)
    return clf.fit(np.vstack([X, -X]), np.concatenate([y, 1 - y]))


def stack_walk_forward(v: pd.DataFrame, cols: list[str], test_years: list[int],
                       first_train_year: int) -> tuple[pd.DataFrame, dict[str, float]]:
    """p_model <- predicción combinada, entrenada con los años anteriores a cada año de prueba."""
    v = v.dropna(subset=["x_mkt"])
    out, coef = [], {}
    for year in test_years:
        tr = v[(v["year"] >= first_train_year) & (v["year"] < year)]
        te = v[v["year"] == year].copy()
        clf = fit_sym(tr[cols].to_numpy(float), tr["y"].to_numpy())
        te["p_model"] = clf.predict_proba(te[cols].to_numpy(float))[:, 1]
        out.append(te)
        coef = dict(zip(cols, clf.coef_[0].round(3)))
    return pd.concat(out), coef


def bootstrap_ll_gain(y, p_new, p_ref, n_boot: int = 1000, seed: int = 0) -> tuple[float, float, float]:
    """Mejora de log loss (ref - nuevo) con IC 95% por bootstrap de partidos."""
    y = np.asarray(y)
    ll = lambda p: -(y * np.log(np.clip(p, EPS, 1 - EPS)) + (1 - y) * np.log(np.clip(1 - p, EPS, 1 - EPS)))
    diff = ll(np.asarray(p_ref)) - ll(np.asarray(p_new))
    rng = np.random.default_rng(seed)
    boots = [diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(n_boot)]
    return float(diff.mean()), float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


def roi_ci(bets: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> tuple[float, float]:
    """IC 95% del ROI con apuesta fija, remuestreando días (apuestas del mismo día no son independientes)."""
    if len(bets) < 10:
        return np.nan, np.nan
    flat = np.where(bets["won"], bets["odds"] - 1, -1.0)
    days = bets["date"].to_numpy()
    uniq, inv = np.unique(days, return_inverse=True)
    pnl_day = np.bincount(inv, weights=flat)
    n_day = np.bincount(inv)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(uniq), (n_boot, len(uniq)))
    rois = pnl_day[idx].sum(1) / n_day[idx].sum(1)
    return float(np.percentile(rois, 2.5)), float(np.percentile(rois, 97.5))


def evaluate_bets(pred: pd.DataFrame, books=("avg", "b365", "ps", "max"), edges=(0.02, 0.05)) -> pd.DataFrame:
    rows = []
    for book in books:
        for e in edges:
            bets, s = simulate_bets(pred, BetConfig(book=book, min_edge=e))
            lo, hi = roi_ci(bets)
            rows.append({"cuota": book, "EV mínimo": e, "apuestas": s["bets"], "acierto": s["hit_rate"],
                         "cuota media": s["avg_odds"], "ROI fijo": s["flat_roi"], "IC 95% bajo": lo,
                         "IC 95% alto": hi, "bankroll final (Kelly 1/4)": s["final_bankroll"],
                         "años con ROI > 0": _years_positive(bets)})
    return pd.DataFrame(rows)


def _years_positive(bets: pd.DataFrame) -> str:
    if bets.empty:
        return "-"
    flat = np.where(bets["won"], bets["odds"] - 1, -1.0)
    by = pd.Series(flat).groupby(bets["date"].str[:4].to_numpy()).sum()
    return f"{int((by > 0).sum())}/{len(by)}"


def metrics_row(y, p) -> dict[str, float]:
    return _metrics(np.asarray(y), np.asarray(p))
