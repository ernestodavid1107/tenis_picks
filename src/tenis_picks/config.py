"""Rutas y constantes del proyecto."""
from __future__ import annotations

import os
from pathlib import Path

# Por defecto, el directorio desde donde se corre el comando (la raíz del repo)
ROOT = Path(os.environ.get("TENIS_PICKS_ROOT", Path.cwd()))
DATA_DIR = Path(os.environ.get("TENIS_PICKS_DATA", ROOT / "data"))
RAW_DIR = DATA_DIR / "raw"
DB_PATH = Path(os.environ.get("TENIS_PICKS_DB", DATA_DIR / "tenis.db"))
REPORTS_DIR = ROOT / "reports"

TOURS = ("atp", "wta")

# tennis-data.co.uk: ATP desde 2000, WTA desde 2007
TENNISDATA_FIRST_YEAR = {"atp": 2000, "wta": 2007}
# Sackmann: usamos desde 2000 para no inflar la base (hay datos desde 1968)
SACKMANN_FIRST_YEAR = {"atp": 2000, "wta": 2000}

SURFACES = ("Hard", "Clay", "Grass", "Carpet")
