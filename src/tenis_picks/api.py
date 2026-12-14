"""API mínima (FastAPI). Corre con: uvicorn tenis_picks.api:app --reload"""
from __future__ import annotations

from functools import lru_cache

from fastapi import FastAPI, HTTPException, Query

from .db import connect
from .predictor import Predictor, kelly_stake

app = FastAPI(title="tenis_picks", version="0.1.0")


@lru_cache(maxsize=2)
def predictor(tour: str) -> Predictor:
    with connect() as con:
        return Predictor.build(con, tour)


def _tour(tour: str) -> str:
    if tour not in ("atp", "wta"):
        raise HTTPException(400, "tour debe ser atp o wta")
    return tour


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/players")
def players(tour: str = "atp", q: str = "") -> list[str]:
    return predictor(_tour(tour)).players(q)[:50]


@app.get("/predict")
def predict(
    p1: str, p2: str, tour: str = "atp", surface: str = "Hard",
    best_of: int = Query(3, ge=3, le=5),
    odds1: float | None = None, odds2: float | None = None,
) -> dict:
    try:
        res = predictor(_tour(tour)).predict(p1, p2, surface, best_of)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    p = res["p1_win"]
    for side, odds, prob in (("player1", odds1, p), ("player2", odds2, 1 - p)):
        if odds:
            res[f"{side}_value"] = {"odds": odds, "ev": prob * odds - 1, "kelly_stake": kelly_stake(prob, odds)}
    return res
