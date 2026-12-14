"""Fase 2, paso 2: ratings de saque/resto con datos de Sackmann y modelo punto a punto.

Ratings de saque y resto (estilo Elo, pero sobre puntos):
  P(i gana un punto con su saque contra j) = base_superficie + s_i - r_j
Tras cada partido, con el % real de puntos ganados al saque:
  s_i += a_i * (observado - esperado),   r_j -= a_j * (observado - esperado)
donde a decrece con la experiencia. Se actualiza torneo por torneo: un partido solo ve ratings
de torneos que empezaron ANTES (las fechas de Sackmann son el inicio del torneo), sin fuga de datos.

Modelo punto a punto (Markov, puntos independientes): de la probabilidad de ganar un punto al
saque de cada jugador se obtiene la de ganar un juego, un tie-break, un set y el partido, y la
distribución completa del marcador en juegos (handicap y totales de juegos).
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache

import numpy as np
import pandas as pd

from .elo import norm_surface

ALPHA_MAX, ALPHA_MIN, ALPHA_HALF = 0.25, 0.03, 10.0  # tasa de aprendizaje según # de partidos


def _alpha(n: int) -> float:
    return ALPHA_MIN + (ALPHA_MAX - ALPHA_MIN) * ALPHA_HALF / (ALPHA_HALF + n)


def player_rows(sk: pd.DataFrame) -> pd.DataFrame:
    """Una fila por partido de Sackmann con estadísticas: % de puntos ganados al saque de cada lado."""
    d = sk.copy()
    d["t"] = pd.to_numeric(d["tourney_date"], errors="coerce")
    for side in ("w", "l"):
        won = d[f"{side}_1stWon"] + d[f"{side}_2ndWon"]
        d[f"{side}_spw"] = won / d[f"{side}_svpt"]
    ok = (d["w_svpt"] >= 20) & (d["l_svpt"] >= 20) & d["w_spw"].between(0, 1) & d["l_spw"].between(0, 1)
    d = d[ok & d["t"].notna()].copy()
    d["surface"] = d["surface"].fillna("Hard").map(norm_surface)
    return d.sort_values("t", kind="mergesort")


def run_serve_ratings(sk: pd.DataFrame, base_before: int = 20100101) -> tuple[pd.DataFrame, dict]:
    """Ratings de saque (s) y resto (r) DESPUÉS de cada torneo en que jugó cada jugador.

    Devuelve (tabla player, t, s, r, n_srv; bases por superficie). `t` = inicio del torneo
    (yyyymmdd). Para un partido de un torneo que empieza en T se usa la última fila con t < T.
    Las bases (% medio de puntos ganados al saque por superficie) se fijan con los partidos
    anteriores a `base_before`, para no usar información del periodo de prueba.
    """
    d = player_rows(sk)
    early = d[d["t"] < base_before]
    early = early if len(early) > 1000 else d
    bases = {surf: float(np.r_[g["w_spw"], g["l_spw"]].mean()) for surf, g in early.groupby("surface")}
    default = float(np.r_[early["w_spw"], early["l_spw"]].mean())
    s, r, n = defaultdict(float), defaultdict(float), defaultdict(int)
    out = []
    for t, g in d.groupby("t", sort=True):
        pending_s, pending_r = defaultdict(float), defaultdict(float)
        for w, l, surf, ws, ls in g[["winner_name", "loser_name", "surface", "w_spw", "l_spw"]].itertuples(index=False):
            base = bases.get(surf, default)
            for srv, ret, obs in ((w, l, ws), (l, w, ls)):
                err = obs - (base + s[srv] - r[ret])
                pending_s[srv] += _alpha(n[srv]) * err
                pending_r[ret] -= _alpha(n[ret]) * err
            n[w] += 1
            n[l] += 1
        for p in set(pending_s) | set(pending_r):
            s[p] += pending_s[p]
            r[p] += pending_r[p]
            out.append((p, int(t), s[p], r[p], n[p]))
    bases["_default"] = default
    return pd.DataFrame(out, columns=["player", "t", "s", "r", "n_srv"]), bases


# ---------------------------------------------------------------- modelo punto a punto

def p_game(p):
    """Probabilidad de ganar un juego con el saque, ganando cada punto con prob. p."""
    p = np.asarray(p, dtype=float)
    q = 1 - p
    deuce = p * p / (1 - 2 * p * q)
    return p**4 * (1 + 4 * q + 10 * q**2) + 20 * p**3 * q**3 * deuce


def _tiebreak(pa, pb):
    """Tie-break a 7 (diferencia de 2). A saca el primer punto; luego se alterna cada 2 puntos."""
    pa, pb = np.asarray(pa, float), np.asarray(pb, float)
    # dp[i][j] = prob de llegar a i-j
    dp = {(0, 0): np.ones_like(pa)}
    win = np.zeros_like(pa)
    for total in range(12):
        for i in range(total + 1):
            j = total - i
            if (i, j) not in dp or i >= 7 or j >= 7:
                continue
            server_a = ((total + 1) // 2) % 2 == 0
            pw = pa if server_a else 1 - pb
            dp[(i + 1, j)] = dp.get((i + 1, j), 0) + dp[(i, j)] * pw
            dp[(i, j + 1)] = dp.get((i, j + 1), 0) + dp[(i, j)] * (1 - pw)
    for j in range(6):
        win = win + dp.get((7, j), 0)
    # 6-6: a partir de ahí, pares de puntos (uno con cada saque): ganar ambos / perder ambos
    a2 = pa * (1 - pb)
    b2 = (1 - pa) * pb
    win = win + dp[(6, 6)] * a2 / (a2 + b2)
    return win


def set_distribution(pa, pb):
    """Distribución del marcador de un set, A saca primero.

    Devuelve dict (juegos_A, juegos_B) -> prob (arrays). pa, pb: prob. de ganar punto al saque.
    """
    ga, gb = p_game(pa), p_game(pb)
    tb = _tiebreak(pa, pb)
    dp = {(0, 0): np.ones_like(np.asarray(ga, float))}
    final = {}
    for total in range(12):
        for i in range(total + 1):
            j = total - i
            if (i, j) not in dp:
                continue
            pr = dp.pop((i, j))
            if (i >= 6 or j >= 6) and abs(i - j) >= 2:
                final[(i, j)] = final.get((i, j), 0) + pr
                continue
            pw = ga if total % 2 == 0 else 1 - gb
            for k, pk in (((i + 1, j), pw), ((i, j + 1), 1 - pw)):
                dp[k] = dp.get(k, 0) + pr * pk
    for (i, j), pr in dp.items():
        if (i, j) == (6, 6):
            final[(7, 6)] = final.get((7, 6), 0) + pr * tb
            final[(6, 7)] = final.get((6, 7), 0) + pr * (1 - tb)
        elif abs(i - j) >= 2:
            final[(i, j)] = final.get((i, j), 0) + pr
    return final


def match_distribution(pa, pb, best_of: int = 3, max_games: int = 80):
    """Probabilidad de que gane A y distribución de juegos totales y diferencia de juegos.

    Devuelve (p_win_A, total_games[N, max_games], diff_games[N, 2*max_games+1] con offset max_games).
    Supuesto: tie-break en todos los sets y A saca primero (el sorteo inicial es 50/50; se promedia).
    """
    pa, pb = np.atleast_1d(np.asarray(pa, float)), np.atleast_1d(np.asarray(pb, float))
    n = len(pa)
    need = best_of // 2 + 1
    res_tot = np.zeros((n, max_games))
    res_diff = np.zeros((n, 2 * max_games + 1))
    res_win = np.zeros(n)
    for first_a in (True, False):
        sets = {True: set_distribution(pa, pb), False: {(i, j): v for (j, i), v in set_distribution(pb, pa).items()}}
        # estado: (sets_A, sets_B, A_saca_primero_en_este_set) -> matriz [N, total, diff]
        # Distribución conjunta (juegos totales, diferencia) como dict {(tot, diff): prob[N]}
        state = {(0, 0, first_a): {(0, 0): np.ones(n)}}
        for _ in range(2 * need - 1):
            new = {}
            for (sa, sb, a_first), dist in state.items():
                if sa == need or sb == need:
                    new.setdefault((sa, sb, a_first), {})
                    for k, v in dist.items():
                        new[(sa, sb, a_first)][k] = new[(sa, sb, a_first)].get(k, 0) + v
                    continue
                for (gi, gj), ps in sets[a_first].items():
                    nxt_first = a_first if (gi + gj) % 2 == 0 else not a_first
                    key = (sa + (gi > gj), sb + (gj > gi), nxt_first)
                    tgt = new.setdefault(key, {})
                    for (tot, diff), v in dist.items():
                        k2 = (tot + gi + gj, diff + gi - gj)
                        tgt[k2] = tgt.get(k2, 0) + v * ps
            state = new
        for (sa, sb, _), dist in state.items():
            for (tot, diff), v in dist.items():
                res_tot[:, min(tot, max_games - 1)] += 0.5 * v
                res_diff[:, diff + max_games] += 0.5 * v
                if sa == need:
                    res_win += 0.5 * v
    return res_win, res_tot, res_diff


def match_win_prob(pa, pb, best_of: int = 3) -> np.ndarray:
    """Solo la probabilidad de ganar (más rápido que la distribución completa)."""
    pa, pb = np.atleast_1d(np.asarray(pa, float)), np.atleast_1d(np.asarray(pb, float))
    out = np.zeros(len(pa))
    need = best_of // 2 + 1
    for first_a in (True, False):
        sd_a, sd_b = set_distribution(pa, pb), set_distribution(pb, pa)
        # prob. de ganar el set y de que el siguiente set lo saque A primero
        def summarize(a_first):
            win_keep, win_swap, lose_keep, lose_swap = 0, 0, 0, 0
            src = sd_a.items() if a_first else (((j, i), v) for (i, j), v in sd_b.items())
            for (gi, gj), v in src:
                keep = (gi + gj) % 2 == 0
                if gi > gj:
                    win_keep, win_swap = (win_keep + v, win_swap) if keep else (win_keep, win_swap + v)
                else:
                    lose_keep, lose_swap = (lose_keep + v, lose_swap) if keep else (lose_keep, lose_swap + v)
            return win_keep, win_swap, lose_keep, lose_swap
        trans = {True: summarize(True), False: summarize(False)}
        state = {(0, 0, first_a): np.ones(len(pa))}
        for _ in range(2 * need - 1):
            new = {}
            for (sa, sb, af), pr in state.items():
                if sa == need or sb == need:
                    new[(sa, sb, af)] = new.get((sa, sb, af), 0) + pr
                    continue
                wk, ws, lk, ls = trans[af]
                for key, v in (((sa + 1, sb, af), wk), ((sa + 1, sb, not af), ws),
                               ((sa, sb + 1, af), lk), ((sa, sb + 1, not af), ls)):
                    new[key] = new.get(key, 0) + pr * v
            state = new
        out += 0.5 * sum(pr for (sa, _, _), pr in state.items() if sa == need)
    return out
