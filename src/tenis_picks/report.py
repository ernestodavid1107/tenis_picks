"""Genera el reporte de backtest en Markdown."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from .backtest import (BetConfig, calibration_table, expected_calibration_error, prediction_report,
                       simulate_bets, walk_forward, yearly_breakdown)
from .config import REPORTS_DIR

PCT_COLS = {"accuracy", "hit_rate", "flat_roi", "kelly_roi", "max_drawdown", "prob_media",
            "frecuencia_real", "error", "min_edge"}


def md_table(df: pd.DataFrame, index: bool = False) -> str:
    if index:
        df = df.reset_index().rename(columns={"index": ""})

    def fmt(col, x):
        if col in ("n", "bets") and isinstance(x, (int, float)) and not pd.isna(x):
            return f"{int(x):,}"
        if isinstance(x, float):
            if pd.isna(x):
                return "-"
            return f"{x:.1%}" if col in PCT_COLS else f"{x:.4f}" if abs(x) < 10 else f"{x:,.2f}"
        return str(x)

    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    rows = ["| " + " | ".join(fmt(c, v) for c, v in zip(df.columns, r)) + " |" for r in df.itertuples(index=False)]
    return "\n".join([head, sep, *rows])


def load_matches(con: sqlite3.Connection, tour: str, source: str = "tennisdata") -> pd.DataFrame:
    if source == "sackmann":
        from .ingest.sackmann import to_matches
        return to_matches(con, tour)
    return pd.read_sql("SELECT * FROM matches WHERE tour = ? ORDER BY seq", con, params=(tour,))


SWEEP = [BetConfig(book=b, min_edge=e) for b in ("avg", "ps", "max") for e in (0.02, 0.05, 0.10)]
SWEEP_COLS = ["book", "min_edge", "bets", "hit_rate", "avg_odds", "flat_roi", "kelly_roi",
              "final_bankroll", "max_drawdown"]


def tour_report(con: sqlite3.Connection, tour: str, first_test_year: int, out_dir: Path,
                source: str = "tennisdata") -> tuple[str, dict]:
    matches = load_matches(con, tour, source)
    pred, model = walk_forward(matches, first_test_year)
    years = f"{pred['year'].min()}–{pred['year'].max()}"
    lines = [f"## {tour.upper()} (prueba {years}, {len(pred):,} partidos)", ""]

    lines += ["### Precisión de las probabilidades", "",
              "Log loss y Brier: más bajo es mejor. El mercado (Pinnacle sin margen) es la vara a vencer.", "",
              md_table(prediction_report(pred), index=True), ""]

    cal = calibration_table(pred)
    lines += [f"### Calibración del modelo (error medio de calibración: {expected_calibration_error(cal):.2%})", "",
              md_table(cal), ""]

    if pred["odds_avg1"].notna().sum() == 0:
        lines += ["_Sin cuotas en esta fuente: no se simulan apuestas._", ""]
        return "\n".join(lines), {}

    sweep = pd.DataFrame([simulate_bets(pred, cfg)[1] for cfg in SWEEP])[SWEEP_COLS]
    lines += ["### Apuestas simuladas (Kelly 1/4, tope 5% por apuesta, cuotas 1.01–10, ambos jugadores con ≥20 partidos)", "",
              "`flat_roi` = ganancia por unidad apostando siempre lo mismo. `final_bankroll` = bankroll final partiendo de 1.0.", "",
              md_table(sweep), ""]

    bets, summary = simulate_bets(pred, BetConfig())
    lines += ["### Por año (configuración base: cuota promedio, EV ≥ 5%)", "", md_table(yearly_breakdown(bets)), ""]
    lines += ["Coeficientes del modelo (último año entrenado): `" + str(model.coefficients) + "`", ""]

    out_dir.mkdir(parents=True, exist_ok=True)
    bets.to_csv(out_dir / f"bets_{source}_{tour}.csv", index=False)
    return "\n".join(lines), summary


def build_report(con: sqlite3.Connection, tours: tuple[str, ...], first_test_year: int,
                 out_dir: Path = REPORTS_DIR, source: str = "tennisdata") -> Path:
    parts = [f"# Resultados del backtest (fuente: {source})", "",
             "Generado con `tenis-picks backtest`. Ver README para la metodología.", ""]
    for tour in tours:
        text, _ = tour_report(con, tour, first_test_year, out_dir, source)
        parts.append(text)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / ("backtest.md" if source == "tennisdata" else f"backtest_{source}.md")
    out.write_text("\n".join(parts), encoding="utf-8")
    return out
