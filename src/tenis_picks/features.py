"""Fase 2: features extra por partido de tennis-data (saque/resto de Sackmann y contexto).

Todo se calcula con información anterior al partido:
- Saque/resto: ratings de `serve.py` de torneos que empezaron antes del torneo del partido.
- Contexto (con las fechas reales de tennis-data): días desde el último partido, partidos y
  sets en los últimos días (fatiga), regreso tras ausencia larga, retiro en el partido
  anterior, cambio de huso horario desde el torneo anterior (viaje), jugar en casa y H2H.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from .elo import VOID_PATTERN, norm_surface
from .link import link_matches, name_map
from .locations import lookup
from .serve import match_win_prob, run_serve_ratings

LAYOFF_DAYS = 45


def canonical_names(td: pd.DataFrame, sk: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Agrega w_id/l_id (nombre de Sackmann si se pudo unir; si no, el de tennis-data) y sk_t
    (inicio del torneo según Sackmann). Devuelve (td enriquecido, links)."""
    links = link_matches(td, sk)
    nm = name_map(links)
    out = td.copy()
    out["w_id"] = out["winner"].map(nm).fillna(out["winner"])
    out["l_id"] = out["loser"].map(nm).fillna(out["loser"])
    t = sk.loc[links["sk_id"], "tourney_date"].to_numpy()
    out["sk_t"] = pd.Series(t, index=links["td_id"].to_numpy()).reindex(out.index)
    games = sk.loc[links["sk_id"], "score"].map(total_games).to_numpy()
    out["total_games"] = pd.Series(games, index=links["td_id"].to_numpy()).reindex(out.index)
    return out, links


def total_games(score: object) -> float:
    """Juegos totales de un marcador de Sackmann ('6-4 7-6(5)' -> 23). NaN si hubo retiro o W/O.
    Un super tie-break ('[10-8]' o '1-0') cuenta como un juego."""
    s = str(score)
    if not s or s == "nan" or re.search(r"RET|W/O|DEF|Def|unfinished|In Progress", s, re.I):
        return np.nan
    total = 0
    for a, b in re.findall(r"(\d+)-(\d+)", re.sub(r"\(\d+\)", "", s)):
        a, b = int(a), int(b)
        total += a + b if max(a, b) <= 7 else 1
    return float(total) if total else np.nan


def serve_features(td: pd.DataFrame, sk: pd.DataFrame, tour: str) -> pd.DataFrame:
    """Columnas w_s, w_r, w_nsrv, l_s, l_r, l_nsrv, p_pts (prob. del modelo punto a punto
    de que gane el ganador real; se usa luego desde la vista jugador1/jugador2), base."""
    ratings, bases = run_serve_ratings(sk[sk["tour"] == tour])
    d = td.copy()
    est = pd.to_datetime(d["date"]) - pd.Timedelta(days=14)
    key = d["sk_t"].fillna(est.dt.strftime("%Y%m%d").astype(int)).astype(int)
    d["_key"] = key.to_numpy()
    d["_i"] = np.arange(len(d))
    ratings = ratings.sort_values("t")
    for side in ("w", "l"):
        left = d[["_i", "_key", f"{side}_id"]].rename(columns={f"{side}_id": "player"}).sort_values("_key")
        m = pd.merge_asof(left, ratings, left_on="_key", right_on="t", by="player",
                          allow_exact_matches=False).sort_values("_i")
        d[f"{side}_s"] = m["s"].fillna(0.0).to_numpy()
        d[f"{side}_r"] = m["r"].fillna(0.0).to_numpy()
        d[f"{side}_nsrv"] = m["n_srv"].fillna(0).to_numpy()
    base = d["surface"].map(lambda s: bases.get(norm_surface(s), bases["_default"])).to_numpy(float)
    d["base_spw"] = base
    return d.drop(columns=["_key", "_i"])


def context_features(td: pd.DataFrame) -> pd.DataFrame:
    """Fatiga, viaje, regreso, retiro previo, casa y H2H para ganador (w_) y perdedor (l_)."""
    d = td.copy()
    d["_d"] = pd.to_datetime(d["date"])
    ioc_lon = d["location"].map(lookup)
    d["_ioc"] = [x[0] for x in ioc_lon]
    d["_lon"] = [x[1] for x in ioc_lon]
    void = d["comment"].fillna("").str.contains(VOID_PATTERN, case=False).to_numpy()
    retired = d["comment"].fillna("").str.contains("retir", case=False).to_numpy()
    sets = (d["w_sets"].fillna(2) + d["l_sets"].fillna(0)).to_numpy()

    # Historial por jugador en orden cronológico (seq)
    long = pd.concat([
        pd.DataFrame({"i": np.arange(len(d)), "side": "w", "player": d["w_id"].to_numpy(), "opp": d["l_id"].to_numpy(),
                      "won": 1, "ret_self": False}),
        pd.DataFrame({"i": np.arange(len(d)), "side": "l", "player": d["l_id"].to_numpy(), "opp": d["w_id"].to_numpy(),
                      "won": 0, "ret_self": retired}),
    ])
    long["seq"] = d["seq"].to_numpy()[long["i"]]
    long["d"] = d["_d"].to_numpy()[long["i"]]
    long["lon"] = d["_lon"].to_numpy()[long["i"]]
    long["tourn"] = d["tournament"].to_numpy()[long["i"]]
    long["sets"] = sets[long["i"]]
    long["void"] = void[long["i"]]
    long = long.sort_values(["player", "seq", "side"]).reset_index(drop=True)

    g = long.groupby("player", sort=False)
    prev_d = g["d"].shift(1)
    long["days_rest"] = (long["d"] - prev_d).dt.days
    long["prev_ret"] = g["ret_self"].shift(1).fillna(False).astype(bool)
    prev_lon = g["lon"].shift(1)
    prev_tourn = g["tourn"].shift(1)
    dlon = (long["lon"] - prev_lon).abs()
    dlon = np.minimum(dlon, 360 - dlon)
    # Cambio de huso horario solo cuenta si cambió de torneo y el viaje fue reciente (≤ 10 días)
    new_tourn = (long["tourn"] != prev_tourn)
    long["tz_shift"] = np.where(new_tourn & (long["days_rest"] <= 10), dlon / 15.0, 0.0)
    long["tz_shift"] = long["tz_shift"].fillna(0.0)

    # Partidos y sets jugados en ventanas recientes (sin contar el actual)
    def window_sum(col_vals: pd.Series, days: int) -> np.ndarray:
        res = np.zeros(len(long))
        for _, idx in long.groupby("player", sort=False).indices.items():
            dd = long["d"].to_numpy()[idx].astype("datetime64[D]").astype(np.int64)
            v = col_vals.to_numpy()[idx].astype(float)
            cs = np.concatenate([[0.0], np.cumsum(v)])
            lo = np.searchsorted(dd, dd - days, side="left")
            pos = np.arange(len(idx))
            res[idx] = cs[pos] - cs[lo]
        return res

    played = (~long["void"]).astype(float)
    long["m14"] = window_sum(played, 14)
    long["sets3"] = window_sum(long["sets"].where(~long["void"], 0), 3)
    long["n_prev"] = g.cumcount()

    # H2H: victorias previas contra este rival
    pair = long["player"] + "|" + long["opp"]
    long["h2h_w"] = long.assign(pair=pair).groupby("pair")["won"].cumsum() - long["won"]
    long["h2h_n"] = long.assign(pair=pair).groupby("pair").cumcount()

    cols = ["days_rest", "prev_ret", "tz_shift", "m14", "sets3", "h2h_w", "h2h_n", "n_prev"]
    for side in ("w", "l"):
        part = long[long["side"] == side].set_index("i")[cols].sort_index()
        for c in cols:
            d[f"{side}_{c}"] = part[c].to_numpy()

    # Casa: país del jugador (Sackmann ioc) = país del torneo -> se llena desde fuera si hay ioc
    return d.drop(columns=["_d", "_lon"])


def add_home(d: pd.DataFrame, sk: pd.DataFrame) -> pd.DataFrame:
    """w_home / l_home: el jugador representa al país del torneo (IOC de Sackmann)."""
    ioc = pd.concat([sk[["winner_name", "winner_ioc"]].set_axis(["p", "ioc"], axis=1),
                     sk[["loser_name", "loser_ioc"]].set_axis(["p", "ioc"], axis=1)]).dropna()
    ioc = ioc.drop_duplicates("p", keep="last").set_index("p")["ioc"]
    d = d.copy()
    for side in ("w", "l"):
        d[f"{side}_home"] = (d[f"{side}_id"].map(ioc) == d["_ioc"]).astype(float)
    return d.drop(columns=["_ioc"])


def build_all(td: pd.DataFrame, sk: pd.DataFrame, tour: str) -> pd.DataFrame:
    """td de un tour (con columnas de Elo) -> td con todas las features de Fase 2."""
    d, _ = canonical_names(td, sk)
    d = serve_features(d, sk, tour)
    d = context_features(d)
    return add_home(d, sk)
