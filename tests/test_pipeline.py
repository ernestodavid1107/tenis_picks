import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from tenis_picks import api
from tenis_picks.backtest import BetConfig, calibration_table, prediction_report, simulate_bets, walk_forward
from tenis_picks.db import connect
from tenis_picks.elo import expected, k_factor, run_elo
from tenis_picks.ingest import tennisdata
from tenis_picks.ingest.tennisdata import normalize_name
from tenis_picks.predictor import Predictor, kelly_stake
from tenis_picks.report import build_report, load_matches


def test_normalize_name():
    assert normalize_name(" Del Potro  J. M. ") == "Del Potro J.M."


def test_elo_basics():
    assert expected(1500, 1500) == 0.5
    assert expected(1700, 1500) > 0.75
    assert k_factor(0) > k_factor(100)


def test_elo_is_pre_match():
    df = pd.DataFrame({"seq": [0, 1], "winner": ["A", "A"], "loser": ["B", "B"], "surface": ["Hard", "Clay"],
                       "date": ["2020-01-01", "2020-01-02"], "comment": ["Completed", "Completed"]})
    rated, state = run_elo(df)
    assert rated.loc[0, "w_elo"] == 1500 and rated.loc[0, "l_elo"] == 1500
    assert rated.loc[1, "w_elo"] > 1500                  # ya refleja el partido 0
    assert rated.loc[1, "w_selo"] == 1500                # arcilla aún sin partidos
    assert state.overall["A"] + state.overall["B"] == 3000  # Elo conserva puntos


def test_walkover_does_not_update():
    df = pd.DataFrame({"seq": [0], "winner": ["A"], "loser": ["B"], "surface": ["Hard"],
                       "date": ["2020-01-01"], "comment": ["Walkover"]})
    _, state = run_elo(df)
    assert state.overall["A"] == 1500


def test_full_pipeline(data_env, tmp_path):
    con = connect(tmp_path / "t.db")
    n = tennisdata.ingest(con, data_env / "raw" / "tennisdata")
    assert n == 2 * 8 * 600
    m = load_matches(con, "atp")
    assert m["seq"].is_monotonic_increasing and m["date"].is_monotonic_increasing

    pred, model = walk_forward(m, first_test_year=2015)
    assert set(pred["year"].unique()) == {2015, 2016, 2017}
    rep = prediction_report(pred)
    # el modelo aprende algo real en datos sintéticos con habilidad latente
    assert rep.loc["modelo (logística)", "accuracy"] > 0.6
    cal = calibration_table(pred)
    assert (cal["error"].abs() < 0.15).all()

    bets, summary = simulate_bets(pred, BetConfig(book="max", min_edge=0.02))
    assert summary["bets"] == len(bets) > 0
    assert (bets["ev"] >= 0.02).all() and (bets["kelly"] <= 0.05).all()

    out = build_report(con, ("atp", "wta"), 2015, tmp_path / "reports")
    assert "Calibración" in out.read_text()

    pr = Predictor.build(con, "atp")
    res = pr.predict("Player00 A.", "Player01 B.", "Clay")
    assert 0 < res["p1_win"] < 1
    rev = pr.predict("Player01 B.", "Player00 A.", "Clay")
    assert np.isclose(res["p1_win"] + rev["p1_win"], 1.0)


def test_kelly():
    assert kelly_stake(0.5, 1.8) == 0.0
    assert 0 < kelly_stake(0.6, 2.0) <= 0.05


def test_api(data_env, tmp_path, monkeypatch):
    db = tmp_path / "api.db"
    with connect(db) as con:
        tennisdata.ingest(con, data_env / "raw" / "tennisdata")
    monkeypatch.setattr(api, "connect", lambda: connect(db))
    api.predictor.cache_clear()
    c = TestClient(api.app)
    assert c.get("/players", params={"q": "player00"}).json() == ["Player00 A."]
    r = c.get("/predict", params={"p1": "Player00 A.", "p2": "Player01 B.", "odds1": 2.0, "odds2": 1.9})
    assert r.status_code == 200 and "player1_value" in r.json()
    assert c.get("/predict", params={"p1": "Nadie X.", "p2": "Player01 B."}).status_code == 404


def test_import_tennisdata_detects_tour(tmp_path):
    from tenis_picks.fetch import import_tennisdata_files
    from conftest import make_synthetic
    df = make_synthetic("wta", range(2020, 2021), per_year=10)[2020].rename(columns={"Series": "Tier"})
    src = tmp_path / "2020 (1).xlsx"
    df.to_excel(src, index=False)
    out = import_tennisdata_files([src], tmp_path / "out")
    assert [p.name for p in out] == ["wta_2020.csv"]
