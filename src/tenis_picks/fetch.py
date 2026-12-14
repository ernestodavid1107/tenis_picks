"""Descarga de datos crudos.

Fuentes (gratuitas):
- tennis-data.co.uk: resultados ATP/WTA con cuotas de cierre (Pinnacle, Bet365, máximo y promedio).
- Jeff Sackmann (github.com/JeffSackmann/tennis_atp y tennis_wta): resultados y estadísticas de saque.
  Licencia CC BY-NC-SA 4.0: solo uso NO comercial, con atribución.

Los Excel de tennis-data se convierten a CSV para guardarlos de forma compacta.
"""
from __future__ import annotations

import datetime as dt
import io
import logging
from pathlib import Path

import pandas as pd
import requests

from .config import RAW_DIR, SACKMANN_FIRST_YEAR, TENNISDATA_FIRST_YEAR, TOURS

log = logging.getLogger(__name__)

TENNISDATA_URL = "https://www.tennis-data.co.uk/{year}{suffix}/{year}.{ext}"
SACKMANN_URL = "https://raw.githubusercontent.com/JeffSackmann/tennis_{tour}/master/{tour}_matches_{year}.csv"
HEADERS = {"User-Agent": "tenis-picks/0.1 (uso personal, no comercial)"}


def _get(url: str, timeout: int = 60) -> requests.Response | None:
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    if r.status_code == 200 and r.content:
        return r
    log.warning("HTTP %s en %s", r.status_code, url)
    return None


def fetch_tennisdata(tour: str, year: int, out_dir: Path = RAW_DIR / "tennisdata") -> Path | None:
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{tour}_{year}.csv"
    suffix = "" if tour == "atp" else "w"
    for ext in ("xlsx", "xls"):
        r = _get(TENNISDATA_URL.format(year=year, suffix=suffix, ext=ext))
        if r is None:
            continue
        engine = "openpyxl" if ext == "xlsx" else "xlrd"
        try:
            df = pd.read_excel(io.BytesIO(r.content), engine=engine)
        except Exception as exc:  # archivo corrupto o página HTML (p. ej. bloqueo)
            log.warning("No se pudo leer %s %s (%s): %s", tour, year, ext, exc)
            continue
        df.to_csv(out, index=False)
        log.info("tennis-data %s %s: %d partidos", tour, year, len(df))
        return out
    return None


def fetch_sackmann(tour: str, year: int, out_dir: Path = RAW_DIR / "sackmann") -> Path | None:
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{tour}_matches_{year}.csv"
    r = _get(SACKMANN_URL.format(tour=tour, year=year))
    if r is None:
        return None
    out.write_bytes(r.content)
    log.info("sackmann %s %s descargado", tour, year)
    return out


def fetch_all(sources: tuple[str, ...] = ("tennisdata", "sackmann"), last_year: int | None = None) -> dict[str, int]:
    last_year = last_year or dt.date.today().year
    counts = {"tennisdata": 0, "sackmann": 0}
    for tour in TOURS:
        if "tennisdata" in sources:
            for y in range(TENNISDATA_FIRST_YEAR[tour], last_year + 1):
                counts["tennisdata"] += fetch_tennisdata(tour, y) is not None
        if "sackmann" in sources:
            for y in range(SACKMANN_FIRST_YEAR[tour], last_year + 1):
                counts["sackmann"] += fetch_sackmann(tour, y) is not None
    return counts
