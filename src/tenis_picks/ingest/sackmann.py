"""Carga los CSV de Jeff Sackmann a la tabla `sackmann_matches` (estadísticas de saque, etc.).

Licencia de los datos: CC BY-NC-SA 4.0 (https://github.com/JeffSackmann/tennis_atp).
Solo uso no comercial y con atribución a Jeff Sackmann / Tennis Abstract. No redistribuir
los datos en un repositorio público ni usarlos en un producto de pago.

En la Fase 1 el Elo se calcula con tennis-data (mismos nombres que las cuotas); esta tabla
queda lista para las fases siguientes (modelo de puntos de saque/resto).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from ..config import RAW_DIR


def ingest(con: sqlite3.Connection, raw_dir: Path = RAW_DIR / "sackmann") -> int:
    frames = []
    for path in sorted(raw_dir.glob("*_matches_*.csv")):
        df = pd.read_csv(path, low_memory=False)
        df.insert(0, "tour", path.stem.split("_")[0])
        frames.append(df)
    if not frames:
        return 0
    df = pd.concat(frames, ignore_index=True)
    df.to_sql("sackmann_matches", con, if_exists="replace", index=False)
    con.commit()
    return len(df)
