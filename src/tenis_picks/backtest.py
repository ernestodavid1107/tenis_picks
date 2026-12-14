"""Backtest walk-forward: calibración/precisión del modelo y apuestas simuladas con EV+ y Kelly fraccional.

Walk-forward: para predecir el año Y, el modelo se entrena SOLO con partidos de años < Y,
y el Elo de cada partido es el que había antes de jugarse. Así se simula lo que habrías
sabido en ese momento.

Advertencias:
- Las cuotas de tennis-data son de CIERRE. En la vida real apuestas antes, con cuotas
  distintas (a veces mejores, a veces peores).
- "avg" (promedio del mercado) es lo más parecido a una casa típica como Caliente;
  "max" supone que siempre consigues la mejor cuota entre todas las casas (optimista);
  "ps" es Pinnacle, la casa más eficiente.
- Retiros: se liquidan con el resultado oficial (regla común, pero varía por casa).
  Walkovers: anulados.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from .elo import VOID_PATTERN, run_elo
from .model import WinModel, to_player_view

BURN_IN_YEARS = 3


@dataclass
class BetConfig:
    book: str = "avg"            # avg | ps | max | b365
    min_edge: float = 0.05       # EV mínimo: p * cuota - 1
    kelly_fraction: float = 0.25
    max_stake: float = 0.05      # tope por apuesta, fracción del bankroll
    min_odds: float = 1.01
    max_odds: float = 10.0
    min_matches: int = 20        # ambos jugadores con al menos N partidos en el Elo


def walk_forward(matches: pd.DataFrame, first_test_year: int) -> tuple[pd.DataFrame, WinModel]:
    """Devuelve vista jugador1/jugador2 de los años de prueba con columna p_model."""
    rated, _ = run_elo(matches)
    v = to_player_view(rated)
    v = v[~v["comment"].str.contains(VOID_PATTERN, case=False, na=False)]
    start = int(v["year"].min()) + BURN_IN_YEARS
    preds, model = [], None
    for year in sorted(y for y in v["year"].unique() if y >= first_test_year):
        train = v[(v["year"] >= start) & (v["year"] < year)]
        test = v[v["year"] == year].copy()
        model = WinModel().fit(train)
        test["p_model"] = model.predict(test)
        preds.append(test)
    if not preds:
        raise ValueError("No hay años de prueba; revisa first_test_year")
    return pd.concat(preds), model


def devig(o1: np.ndarray, o2: np.ndarray) -> np.ndarray:
    """Probabilidad implícita del jugador 1 quitando el margen (normalización proporcional)."""
    i1, i2 = 1.0 / o1, 1.0 / o2
    return i1 / (i1 + i2)


def _metrics(y: np.ndarray, p: np.ndarray) -> dict[str, float]:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return {
        "n": int(len(y)),
        "accuracy": float(np.mean((p > 0.5) == (y == 1))),
        "log_loss": float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))),
        "brier": float(np.mean((p - y) ** 2)),
    }


def prediction_report(pred: pd.DataFrame) -> pd.DataFrame:
    """Compara modelo, Elo puro y mercado (Pinnacle sin margen) en el mismo subconjunto."""
    rows = {"modelo (logística)": _metrics(pred["y"].to_numpy(), pred["p_model"].to_numpy()),
            "Elo puro": _metrics(pred["y"].to_numpy(), pred["p_elo"].to_numpy())}
    m = pred.dropna(subset=["odds_ps1", "odds_ps2"])
    if len(m):
        y = m["y"].to_numpy()
        rows["modelo (partidos con cuota PS)"] = _metrics(y, m["p_model"].to_numpy())
        rows["mercado Pinnacle sin margen"] = _metrics(y, devig(m["odds_ps1"].to_numpy(), m["odds_ps2"].to_numpy()))
    return pd.DataFrame(rows).T


def calibration_table(pred: pd.DataFrame, col: str = "p_model", bins: int = 10) -> pd.DataFrame:
    # Usamos ambos lados para que la tabla sea simétrica (0-10% espeja 90-100%)
    p = np.concatenate([pred[col].to_numpy(), 1 - pred[col].to_numpy()])
    y = np.concatenate([pred["y"].to_numpy(), 1 - pred["y"].to_numpy()])
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges) - 1, 0, bins - 1)
    rows = []
    for b in range(bins):
        mask = idx == b
        if mask.sum() == 0:
            continue
        rows.append({"rango": f"{edges[b]:.0%}-{edges[b+1]:.0%}", "n": int(mask.sum()),
                     "prob_media": float(p[mask].mean()), "frecuencia_real": float(y[mask].mean())})
    t = pd.DataFrame(rows)
    t["error"] = t["frecuencia_real"] - t["prob_media"]
    return t


def expected_calibration_error(t: pd.DataFrame) -> float:
    return float((t["n"] * t["error"].abs()).sum() / t["n"].sum())


def simulate_bets(pred: pd.DataFrame, cfg: BetConfig) -> tuple[pd.DataFrame, dict]:
    o1, o2 = pred[f"odds_{cfg.book}1"].to_numpy(float), pred[f"odds_{cfg.book}2"].to_numpy(float)
    p1 = pred["p_model"].to_numpy(float)
    ev1, ev2 = p1 * o1 - 1, (1 - p1) * o2 - 1
    side1 = np.nan_to_num(ev1, nan=-1) >= np.nan_to_num(ev2, nan=-1)
    p = np.where(side1, p1, 1 - p1)
    o = np.where(side1, o1, o2)
    ev = np.where(side1, ev1, ev2)
    won = np.where(side1, pred["y"].to_numpy() == 1, pred["y"].to_numpy() == 0)
    experienced = (pred["n1"].to_numpy() >= cfg.min_matches) & (pred["n2"].to_numpy() >= cfg.min_matches)
    ok = (~np.isnan(o)) & (ev >= cfg.min_edge) & (o >= cfg.min_odds) & (o <= cfg.max_odds) & experienced

    bets = pred.loc[ok, ["tour", "date", "tournament", "round", "surface", "player1", "player2"]].copy()
    bets["pick"] = np.where(side1[ok], bets["player1"], bets["player2"])
    bets["p"], bets["odds"], bets["ev"], bets["won"] = p[ok], o[ok], ev[ok], won[ok]
    bets["kelly"] = np.minimum(cfg.kelly_fraction * bets["ev"] / (bets["odds"] - 1), cfg.max_stake)
    bets = bets.sort_values("date", kind="mergesort").reset_index(drop=True)

    # Bankroll: las apuestas del mismo día se dimensionan con el bankroll al inicio del día
    bankroll, peak, max_dd = 1.0, 1.0, 0.0
    stakes, pnls, curve = np.zeros(len(bets)), np.zeros(len(bets)), []
    for date, idx in bets.groupby("date").indices.items():
        s = bets["kelly"].to_numpy()[idx] * bankroll
        pnl = np.where(bets["won"].to_numpy()[idx], s * (bets["odds"].to_numpy()[idx] - 1), -s)
        stakes[idx], pnls[idx] = s, pnl
        bankroll += pnl.sum()
        peak = max(peak, bankroll)
        max_dd = max(max_dd, 1 - bankroll / peak)
        curve.append((date, bankroll))
    bets["stake"], bets["pnl"] = stakes, pnls

    flat_pnl = np.where(bets["won"], bets["odds"] - 1, -1.0)
    summary = {
        **asdict(cfg),
        "bets": int(len(bets)),
        "hit_rate": float(bets["won"].mean()) if len(bets) else np.nan,
        "avg_odds": float(bets["odds"].mean()) if len(bets) else np.nan,
        "flat_roi": float(flat_pnl.mean()) if len(bets) else np.nan,
        "kelly_roi": float(pnls.sum() / stakes.sum()) if stakes.sum() > 0 else np.nan,
        "final_bankroll": float(bankroll),
        "max_drawdown": float(max_dd),
    }
    return bets, summary


def yearly_breakdown(bets: pd.DataFrame) -> pd.DataFrame:
    if bets.empty:
        return pd.DataFrame()
    b = bets.assign(year=bets["date"].str[:4], flat=np.where(bets["won"], bets["odds"] - 1, -1.0))
    return b.groupby("year").agg(bets=("won", "size"), hit_rate=("won", "mean"),
                                 flat_roi=("flat", "mean"), pnl_kelly=("pnl", "sum")).reset_index()
