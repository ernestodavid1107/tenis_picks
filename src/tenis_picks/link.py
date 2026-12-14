"""Une tennis-data (cuotas, fecha real del partido) con Sackmann (estadísticas de saque, nombres completos).

Los nombres difieren: tennis-data usa "Alcaraz C." / "Del Potro J.M." (y a veces variantes
como "Lu J.J" y "Lu Jing-Jing" para la misma jugadora); Sackmann usa "Carlos Alcaraz".

Método:
1. Se parte cada nombre en "tokens" de apellido (minúsculas, sin acentos, sin iniciales).
2. Se cruzan partidos del mismo tour cuyo ganador y perdedor comparten un token de apellido y
   cuya fecha de tennis-data cae entre el inicio del torneo de Sackmann y 20 días después.
3. Si hay varios candidatos se prefiere el que también coincide en la inicial del nombre y
   la fecha de torneo más cercana.
4. Con los partidos unidos se arma un diccionario nombre tennis-data -> nombre Sackmann por
   mayoría, que también sirve para unificar las variantes de un mismo jugador.
"""
from __future__ import annotations

import re
import unicodedata

import numpy as np
import pandas as pd

MAX_DAYS = 20  # un Grand Slam dura ~15 días desde el inicio del torneo (más qualy en algunos casos)


def _ascii(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()


def td_tokens(name: str) -> tuple[list[str], str]:
    """'Del Potro J.M.' -> (['del', 'potro', 'delpotro'], 'j')."""
    words = _ascii(name).replace(".", ". ").split()
    initials = []
    while len(words) > 1 and (words[-1].endswith(".") or len(words[-1].strip(".")) <= 2 or "-" in words[-1]
                              and len(words[-1].strip(".")) <= 4):
        initials.insert(0, words.pop())
    parts = [p for w in words for p in re.split(r"[^a-z]+", w) if p]
    return _surname_tokens(parts), (initials[0].strip(".-")[:1] if initials else "")


def _surname_tokens(parts: list[str]) -> list[str]:
    toks = [p for p in parts if len(p) >= 3]
    for i in range(len(parts) - 1):
        toks.append("".join(parts[i:]))
    if not toks and parts:
        toks = ["".join(parts)]
    return list(dict.fromkeys(toks))


def sk_tokens(name: str) -> tuple[list[str], str]:
    """'Juan Martin Del Potro' -> tokens de apellido posibles e inicial 'j'."""
    parts = [p for p in re.split(r"[^a-z]+", _ascii(name)) if p]
    if not parts:
        return [], ""
    toks = _surname_tokens(parts[1:] or parts)
    # Nombres asiáticos que tennis-data escribe con el apellido primero ("Zhang Shuai" -> "Zhang S.")
    toks += [parts[0], *(["".join(parts[:2])] if len(parts) > 1 else [])]
    toks += [p for p in parts[1:] if len(p) == 2]  # apellidos de 2 letras ("Lu", "Xu", "Li")
    return list(dict.fromkeys(toks)), parts[0][:1]


def _explode(df: pd.DataFrame, col: str, fn, prefix: str) -> pd.DataFrame:
    names = pd.Series(df[col].unique())
    parsed = {n: fn(n) for n in names}
    rows = [(n, t, parsed[n][1]) for n in names for t in parsed[n][0]]
    return pd.DataFrame(rows, columns=[col, f"{prefix}tok", f"{prefix}ini"])


def link_matches(td: pd.DataFrame, sk: pd.DataFrame) -> pd.DataFrame:
    """Devuelve, por cada partido de tennis-data unido, el índice del partido de Sackmann.

    td: columnas tour, date (yyyy-mm-dd), winner, loser (índice = id de partido td)
    sk: columnas tour, tourney_date (yyyymmdd int), winner_name, loser_name (índice = id sk)
    """
    a = td[["tour", "date", "winner", "loser"]].copy()
    a["td_id"] = td.index
    a["d"] = pd.to_datetime(a["date"])
    b = sk[["tour", "tourney_date", "winner_name", "loser_name"]].copy()
    b["sk_id"] = sk.index
    b["t"] = pd.to_datetime(b["tourney_date"].astype("Int64").astype(str), format="%Y%m%d", errors="coerce")

    aw = _explode(a, "winner", td_tokens, "w").merge(a, on="winner")
    al = _explode(a, "loser", td_tokens, "l")
    a2 = aw.merge(al, on="loser")
    bw = _explode(b, "winner_name", sk_tokens, "w").merge(b, on="winner_name")
    bl = _explode(b, "loser_name", sk_tokens, "l")
    b2 = bw.merge(bl, on="loser_name")

    m = a2.merge(b2, on=["tour", "wtok", "ltok"], suffixes=("_td", "_sk"))
    lag = (m["d"] - m["t"]).dt.days
    m = m[(lag >= -3) & (lag <= MAX_DAYS)].copy()
    m["lag"] = lag[m.index]
    m["ini_ok"] = ((m["wini_td"] == m["wini_sk"]) | (m["wini_td"] == "")).astype(int) + \
                  ((m["lini_td"] == m["lini_sk"]) | (m["lini_td"] == "")).astype(int)
    m = m.sort_values(["td_id", "ini_ok", "lag"], ascending=[True, False, True])
    m = m.drop_duplicates("td_id")
    # Un partido de Sackmann solo puede unirse a un partido de tennis-data
    m = m.sort_values(["sk_id", "ini_ok", "lag"], ascending=[True, False, True]).drop_duplicates("sk_id")
    return m[["td_id", "sk_id", "winner", "loser", "winner_name", "loser_name", "ini_ok", "lag"]]


def name_map(links: pd.DataFrame) -> dict[str, str]:
    """Nombre tennis-data -> nombre Sackmann, por mayoría de partidos unidos."""
    pairs = pd.concat([links[["winner", "winner_name"]].set_axis(["td", "sk"], axis=1),
                       links[["loser", "loser_name"]].set_axis(["td", "sk"], axis=1)])
    counts = pairs.groupby(["td", "sk"]).size().rename("n").reset_index()
    best = counts.sort_values("n", ascending=False).drop_duplicates("td")
    return dict(zip(best["td"], best["sk"]))
