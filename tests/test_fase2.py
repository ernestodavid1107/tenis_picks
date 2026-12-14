import numpy as np
import pandas as pd

from tenis_picks.features import context_features, total_games
from tenis_picks.link import link_matches, name_map, sk_tokens, td_tokens
from tenis_picks.market import fit_sym, logit
from tenis_picks.serve import match_distribution, match_win_prob, p_game, run_serve_ratings


def test_name_tokens():
    assert td_tokens("Del Potro J.M.") == (["del", "potro", "delpotro"], "j")
    assert td_tokens("Auger-Aliassime F.")[1] == "f"
    toks, ini = sk_tokens("Juan Martin del Potro")
    assert "delpotro" in toks and ini == "j"
    assert "lu" in sk_tokens("Jing Jing Lu")[0] and "lu" in td_tokens("Lu J.J")[0]


def test_link_matches_and_name_map():
    td = pd.DataFrame({"tour": ["atp", "atp"], "date": ["2024-06-03", "2024-06-05"],
                       "winner": ["Alcaraz C.", "Del Potro J.M."], "loser": ["Sinner J.", "Alcaraz C."]})
    sk = pd.DataFrame({"tour": ["atp", "atp", "atp"], "tourney_date": [20240527, 20240527, 20230101],
                       "winner_name": ["Carlos Alcaraz", "Juan Martin del Potro", "Carlos Alcaraz"],
                       "loser_name": ["Jannik Sinner", "Carlos Alcaraz", "Jannik Sinner"]})
    links = link_matches(td, sk)
    assert dict(zip(links["td_id"], links["sk_id"])) == {0: 0, 1: 1}  # el de 2023 queda fuera de la ventana
    assert name_map(links)["Alcaraz C."] == "Carlos Alcaraz"


def test_point_model():
    assert abs(p_game(0.5) - 0.5) < 1e-12
    pa, pb = np.array([0.66, 0.6]), np.array([0.6, 0.66])
    p3 = match_win_prob(pa, pb, 3)
    assert abs(p3[0] + p3[1] - 1) < 1e-9 and p3[0] > 0.5
    assert match_win_prob(pa, pb, 5)[0] > p3[0]  # a 5 sets gana más el mejor
    win, tot, diff = match_distribution(pa, pb, 3)
    assert np.allclose(win, p3) and np.allclose(tot.sum(1), 1) and np.allclose(diff.sum(1), 1)
    assert tot[:, :12].sum() == 0  # mínimo 12 juegos a 3 sets


def test_total_games():
    assert total_games("6-4 7-6(5)") == 23
    assert total_games("6-3 3-6 [10-8]") == 19
    assert np.isnan(total_games("4-3 RET"))


def test_serve_ratings_are_learned():
    rows = []
    for k in range(40):  # A gana muchos puntos al saque
        rows.append({"tour": "atp", "tourney_date": 20100101 + k * 100, "surface": "Hard", "winner_name": "A",
                     "loser_name": "B", "w_svpt": 60, "w_1stWon": 35, "w_2ndWon": 10, "l_svpt": 60,
                     "l_1stWon": 25, "l_2ndWon": 8})
    ratings, bases = run_serve_ratings(pd.DataFrame(rows))
    last = ratings.sort_values("t").groupby("player").last()
    assert last.loc["A", "s"] > last.loc["B", "s"] and last.loc["A", "r"] > last.loc["B", "r"]


def test_context_features_use_only_past():
    td = pd.DataFrame({
        "seq": [0, 1, 2], "date": ["2024-01-01", "2024-01-03", "2024-03-01"],
        "w_id": ["A", "A", "B"], "l_id": ["B", "C", "A"], "tournament": ["T1", "T1", "T2"],
        "location": ["Paris", "Paris", "Tokyo"], "comment": ["Completed", "Retired", "Completed"],
        "w_sets": [2, 1, 2], "l_sets": [0, 0, 1]})
    d = context_features(td)
    assert np.isnan(d.loc[0, "w_days_rest"]) and d.loc[1, "w_days_rest"] == 2
    assert d.loc[1, "w_h2h_n"] == 0 and d.loc[2, "w_h2h_n"] == 1 and d.loc[2, "l_h2h_w"] == 1
    assert d.loc[1, "w_m14"] == 1 and d.loc[0, "w_m14"] == 0
    assert d.loc[2, "w_prev_ret"] == False  # B no se retiró antes  # noqa: E712
    assert d.loc[2, "l_tz_shift"] == 0  # 58 días después: no cuenta como viaje reciente


def test_stacking_is_symmetric():
    rng = np.random.default_rng(0)
    x = rng.normal(0, 1, (500, 2))
    y = (rng.random(500) < 1 / (1 + np.exp(-x[:, 0]))).astype(int)
    clf = fit_sym(x, y)
    p = clf.predict_proba(x)[:, 1]
    q = clf.predict_proba(-x)[:, 1]
    assert np.allclose(p + q, 1)
    assert np.isfinite(logit([0, 1])).all()
