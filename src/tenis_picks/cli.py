"""Línea de comandos: tenis-picks {fetch,ingest,elo,backtest,predict}"""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .config import REPORTS_DIR, TOURS


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="tenis-picks")
    sub = parser.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fetch", help="Descarga datos crudos a data/raw")
    f.add_argument("--source", choices=["tennisdata", "sackmann", "all"], default="all")
    f.add_argument("--last-year", type=int)

    imp = sub.add_parser("import-tennisdata", help="Convierte Excel de tennis-data descargados a mano")
    imp.add_argument("files", nargs="+", type=Path)

    sub.add_parser("ingest", help="Carga data/raw a la base SQLite")

    e = sub.add_parser("elo", help="Muestra el top del Elo actual")
    e.add_argument("--tour", choices=TOURS, default="atp")
    e.add_argument("--top", type=int, default=20)
    e.add_argument("--source", choices=["tennisdata", "sackmann"], default="tennisdata")

    b = sub.add_parser("backtest", help="Backtest walk-forward y reporte en reports/backtest.md")
    b.add_argument("--tour", choices=[*TOURS, "all"], default="all")
    b.add_argument("--first-test-year", type=int, default=2015)
    b.add_argument("--source", choices=["tennisdata", "sackmann"], default="tennisdata",
                   help="sackmann: solo precisión/calibración (no trae cuotas)")

    sub.add_parser("fase2", help="Modelo + mercado, saque/resto y contexto -> reports/fase2.md")

    p = sub.add_parser("predict", help="Probabilidad de victoria para un partido")
    p.add_argument("p1")
    p.add_argument("p2")
    p.add_argument("--tour", choices=TOURS, default="atp")
    p.add_argument("--surface", default="Hard")
    p.add_argument("--best-of", type=int, default=3)

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    if args.cmd == "fetch":
        from .fetch import fetch_all
        sources = ("tennisdata", "sackmann") if args.source == "all" else (args.source,)
        print(fetch_all(sources, args.last_year))
    elif args.cmd == "import-tennisdata":
        from .fetch import import_tennisdata_files
        files = [f for p in args.files for f in (sorted(p.glob("*.xls*")) if p.is_dir() else [p])]
        print(f"{len(import_tennisdata_files(files))} archivos importados")
    elif args.cmd == "ingest":
        from .db import connect
        from .ingest import sackmann, tennisdata
        with connect() as con:
            try:
                print(f"tennis-data: {tennisdata.ingest(con):,} partidos")
            except FileNotFoundError as exc:
                print(f"tennis-data: omitido ({exc})")
            print(f"sackmann:    {sackmann.ingest(con):,} partidos")
    elif args.cmd == "elo":
        from .db import connect
        import pandas as pd

        from .elo import ratings_table, run_elo
        from .report import load_matches
        with connect() as con:
            _, state = run_elo(load_matches(con, args.tour, args.source))
        t = ratings_table(state)
        recent = t["last_match"] >= (pd.Timestamp(t["last_match"].max()) - pd.DateOffset(years=1)).strftime("%Y-%m-%d")
        print(t[recent].head(args.top).to_string(float_format="%.0f"))
    elif args.cmd == "backtest":
        from .db import connect
        from .report import build_report
        tours = TOURS if args.tour == "all" else (args.tour,)
        with connect() as con:
            out = build_report(con, tours, args.first_test_year, REPORTS_DIR, args.source)
        print(f"Reporte: {out}")
    elif args.cmd == "fase2":
        from .db import connect
        from .fase2 import build_report as fase2_report
        with connect() as con:
            print(f"Reporte: {fase2_report(con)}")
    elif args.cmd == "predict":
        from .db import connect
        from .predictor import Predictor
        with connect() as con:
            res = Predictor.build(con, args.tour).predict(args.p1, args.p2, args.surface, args.best_of)
        print(f"{res['player1']} gana con {res['p1_win']:.1%} (Elo puro {res['p1_win_elo']:.1%}) "
              f"vs {res['player2']} en {res['surface']}")


if __name__ == "__main__":
    main()
