"""Reporte de la Fase 2: ¿se le puede ganar al mercado? (reports/fase2.md)

Pasos, cada uno con el mismo backtest walk-forward (prueba 2016–2025):
1. Modelo + mercado: la probabilidad del mercado como feature (stacking).
2. + saque/resto de Sackmann y modelo punto a punto.
3. + contexto (fatiga, viajes, regreso de lesión/ausencia, retiro previo, casa, H2H).

Además: las mismas features sin mercado (¿mejora el modelo por sí solo?), la estrategia
"casa sharp vs casa blanda" y la calibración de juegos totales del modelo punto a punto.
"""
from __future__ import annotations

import sqlite3
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from .backtest import devig, walk_forward
from .config import REPORTS_DIR
from .features import build_all
from .market import (CONTEXT, FEATURE_SETS, add_pairs, bootstrap_ll_gain, evaluate_bets, metrics_row,
                     stack_features, stack_walk_forward)
from .model import _flip_mask
from .report import md_table
from .serve import match_distribution

FIRST_MODEL_YEAR = 2014   # primer año fuera de muestra del modelo de la Fase 1
TEST_YEARS = list(range(2016, 2026))  # Sackmann (saque) llega hasta mayo de 2026; Pinnacle hasta enero de 2026
BOOKS = ("avg", "b365", "ps", "best2", "max")
BOOK_NAMES = {"avg": "promedio (≈ Caliente)", "b365": "Bet365 (casa blanda)", "ps": "Pinnacle (≈ Matchbook)",
              "best2": "mejor de Pinnacle y Bet365", "max": "máxima del mercado (optimista)"}
STANDALONE = {
    "Fase 1 (Elo + ranking)": ["x_mod"],
    "+ saque/resto": ["x_mod", "x_pts", "x_pts_low"],
    "+ contexto": ["x_mod", "x_pts", "x_pts_low", *CONTEXT],
}


def build_view(con: sqlite3.Connection, tour: str) -> pd.DataFrame:
    """Vista jugador1/jugador2 con p_model (Fase 1, fuera de muestra) y todas las features de Fase 2."""
    td = pd.read_sql("SELECT * FROM matches WHERE tour = ? ORDER BY seq", con, params=(tour,))
    sk = pd.read_sql("SELECT * FROM sackmann_matches", con)
    feats = build_all(td, sk, tour)
    pred, _ = walk_forward(feats, FIRST_MODEL_YEAR)
    v = stack_features(add_pairs(pred, feats, _flip_mask(feats.loc[pred.index])))
    v["odds_best21"] = np.fmax(v["odds_ps1"], v["odds_b3651"])
    v["odds_best22"] = np.fmax(v["odds_ps2"], v["odds_b3652"])
    return v


def _bets_table(pred: pd.DataFrame, books=BOOKS, edges=(0.02, 0.05)) -> pd.DataFrame:
    t = evaluate_bets(pred, books=books, edges=edges)
    t["cuota"] = t["cuota"].map(BOOK_NAMES)
    return t


def _fmt_pct(x: float) -> str:
    return "-" if pd.isna(x) else f"{x:+.1%}"


def bets_md(t: pd.DataFrame) -> str:
    t = t.copy()
    t["ROI fijo (IC 95%)"] = [f"{_fmt_pct(r)} ({_fmt_pct(lo)} a {_fmt_pct(hi)})"
                              for r, lo, hi in zip(t["ROI fijo"], t["IC 95% bajo"], t["IC 95% alto"])]
    t["bankroll final (Kelly 1/4)"] = t["bankroll final (Kelly 1/4)"].map(lambda x: f"{x:.2f}")
    t["EV mínimo"] = t["EV mínimo"].map(lambda x: f"{x:.0%}")
    t["acierto"] = t["acierto"].map(lambda x: "-" if pd.isna(x) else f"{x:.1%}")
    t["cuota media"] = t["cuota media"].map(lambda x: "-" if pd.isna(x) else f"{x:.2f}")
    cols = ["cuota", "EV mínimo", "apuestas", "acierto", "cuota media", "ROI fijo (IC 95%)",
            "bankroll final (Kelly 1/4)", "años con ROI > 0"]
    return md_table(t[cols])


def totals_check(v: pd.DataFrame) -> pd.DataFrame:
    """Calibración del modelo punto a punto en juegos totales (partidos a 3 sets con historial de saque)."""
    t = v[v["year"].isin(TEST_YEARS) & (v["nsrv1"] >= 30) & (v["nsrv2"] >= 30)
          & (pd.to_numeric(v["best_of"], errors="coerce") == 3)].dropna(subset=["total_games"])
    pa = np.clip(t["base_spw"] + t["s1"] - t["r2"], 0.3, 0.9).to_numpy()
    pb = np.clip(t["base_spw"] + t["s2"] - t["r1"], 0.3, 0.9).to_numpy()
    _, tot, _ = match_distribution(pa, pb, 3)
    p_over = tot[:, 23:].sum(1)  # más de 22.5 juegos
    actual = t["total_games"].to_numpy() > 22.5
    exp_games = (tot * np.arange(tot.shape[1])).sum(1)
    bins = pd.cut(p_over, [0, 0.3, 0.4, 0.5, 0.6, 0.7, 1.0])
    out = pd.DataFrame({"p": p_over, "o": actual}).groupby(bins, observed=True).agg(
        n=("p", "size"), prob_media=("p", "mean"), frecuencia_real=("o", "mean")).reset_index()
    out = out.rename(columns={out.columns[0]: "rango"})
    out["rango"] = out["rango"].astype(str)
    out.attrs["summary"] = {"n": len(t), "pred": float(exp_games.mean()), "real": float(t["total_games"].mean()),
                            "corr": float(np.corrcoef(exp_games, t["total_games"])[0, 1])}
    return out


def tour_section(v: pd.DataFrame, tour: str) -> str:
    T = v[v["year"].isin(TEST_YEARS)].dropna(subset=["x_mkt"])
    L = [f"## {tour.upper()} (prueba {TEST_YEARS[0]}–{TEST_YEARS[-1]}, {len(T):,} partidos con cuota)", ""]

    # 0. Modelos sin mercado
    rows = {}
    for name, cols in STANDALONE.items():
        r, coef = stack_walk_forward(v, cols, TEST_YEARS, FIRST_MODEL_YEAR)
        rows[name] = metrics_row(r["y"], r["p_model"])
        if name == "+ contexto":
            ctx_coef = coef
    rows["Mercado (cuota promedio sin margen)"] = metrics_row(T["y"], T["p_mkt"])
    L += ["### A. ¿Mejora el modelo por sí solo? (sin usar cuotas)", "",
          md_table(pd.DataFrame(rows).T[["n", "accuracy", "log_loss", "brier"]], index=True), "",
          "Coeficientes del modelo con contexto (último año; positivo = ayuda al jugador 1): `"
          + ", ".join(f"{k}={v_:+.3f}" for k, v_ in ctx_coef.items()) + "`", ""]

    # 1-3. Stacking con el mercado
    ref, res, coefs = None, {}, {}
    perf = []
    for name, cols in FEATURE_SETS.items():
        r, coef = stack_walk_forward(v, cols, TEST_YEARS, FIRST_MODEL_YEAR)
        if ref is None:
            ref = r["p_model"].to_numpy()
        gain, lo, hi = bootstrap_ll_gain(r["y"], r["p_model"], ref)
        m = metrics_row(r["y"], r["p_model"])
        perf.append({"modelo": name, "accuracy": m["accuracy"], "log_loss": m["log_loss"],
                     "mejora log loss vs mercado": f"{gain:+.5f} ({lo:+.5f} a {hi:+.5f})"})
        res[name], coefs[name] = r, coef
    L += ["### B. Modelo + mercado (la cuota como feature)", "",
          "La mejora de log loss es contra el mercado recalibrado (IC 95% por bootstrap). "
          "Si el intervalo incluye 0, la mejora no es distinguible del azar.", "",
          md_table(pd.DataFrame(perf)), "",
          "Coeficientes (último año): " + "; ".join(
              f"**{k}**: `" + ", ".join(f"{a}={b:+.3f}" for a, b in c.items()) + "`" for k, c in coefs.items()), ""]

    L += ["### C. Apuestas simuladas por paso (Kelly 1/4, tope 5%, cuotas 1.01–10)", "",
          "ROI fijo = ganancia por unidad apostando siempre lo mismo. IC 95% remuestreando días.", ""]
    for name, r in res.items():
        L += [f"**{name}**", "", bets_md(_bets_table(r)), ""]

    # Sharp vs blanda
    S = T.dropna(subset=["odds_ps1", "odds_ps2"]).copy()
    S["p_model"] = devig(S["odds_ps1"].to_numpy(), S["odds_ps2"].to_numpy())
    L += ["### D. Estrategia sin modelo: precio justo de Pinnacle, apostar en otra casa", "",
          "Probabilidad = Pinnacle sin margen; se apuesta en Bet365 o al promedio cuando pagan más que eso.", "",
          bets_md(_bets_table(S, books=("b365", "avg"), edges=(0.0, 0.02, 0.05))), ""]

    tc = totals_check(v)
    s = tc.attrs["summary"]
    L += ["### E. Juegos totales con el modelo punto a punto (partidos a 3 sets, línea 22.5)", "",
          f"{s['n']:,} partidos. Juegos esperados {s['pred']:.1f} vs reales {s['real']:.1f}; "
          f"correlación {s['corr']:.2f}.", "", md_table(tc), ""]
    return "\n".join(L)


def build_report(con: sqlite3.Connection, tours=("atp", "wta"), out_dir: Path = REPORTS_DIR) -> Path:
    warnings.filterwarnings("ignore", category=FutureWarning)
    parts = ["# Fase 2: ¿se le puede ganar al mercado?", "",
             "Generado con `tenis-picks fase2`. Metodología y conclusiones en el README.", ""]
    for tour in tours:
        parts.append(tour_section(build_view(con, tour), tour))
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "fase2.md"
    out.write_text("\n".join(parts), encoding="utf-8")
    return out
