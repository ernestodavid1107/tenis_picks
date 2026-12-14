# tenis_picks

Sistema de estadísticas y probabilidades de tenis (ATP y WTA) para encontrar apuestas con valor.
**Fase 1**: histórico → base SQLite → Elo general y por superficie → probabilidad de victoria
pre-partido → backtest de calibración y de apuestas simuladas (EV+ con Kelly fraccional).

> Herramienta de análisis personal. Ningún modelo garantiza ganancias: apuesta solo lo que
> puedas perder.

## Cómo correrlo

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# 1. Datos crudos (ver "Datos" abajo)
tenis-picks fetch --source sackmann            # Sackmann, desde el espejo de Hugging Face
tenis-picks import-tennisdata ~/Descargas/     # Excel de tennis-data.co.uk bajados a mano
#   o bien: git fetch origin data && git archive FETCH_HEAD raw | tar -x -C data/

# 2. Base de datos (data/tenis.db)
tenis-picks ingest

# 3. Elo actual
tenis-picks elo --tour atp --top 20                    # desde tennis-data
tenis-picks elo --tour atp --source sackmann           # desde Sackmann

# 4. Backtest -> reports/backtest.md (o reports/backtest_sackmann.md)
tenis-picks backtest --first-test-year 2015
tenis-picks backtest --source sackmann                 # solo precisión y calibración (sin cuotas)

# 5. Predicción y API
tenis-picks predict "Sinner J." "Alcaraz C." --surface Clay --best-of 5
uvicorn tenis_picks.api:app --reload
#   GET /players?tour=atp&q=sinner
#   GET /predict?tour=atp&p1=Sinner J.&p2=Alcaraz C.&surface=Clay&odds1=1.9&odds2=2.0
#   -> probabilidad, EV y stake Kelly sugerido para cada lado

pytest -q
```

## Datos

| Fuente | Qué trae | Cómo se obtiene | Licencia |
|---|---|---|---|
| [tennis-data.co.uk](https://www.tennis-data.co.uk/alldata.php) | Resultados ATP (2000+) y WTA (2007+), ranking y **cuotas de cierre** (Pinnacle, Bet365, máximo, promedio, Betfair) | Descarga manual de los Excel y `tenis-picks import-tennisdata`. Su Cloudflare bloquea servidores en la nube (incluido GitHub Actions), así que `fetch` no funciona desde ahí. | Gratuito; citar la fuente |
| Jeff Sackmann / Tennis Abstract | Resultados ATP/WTA con estadísticas de saque | El repo original de GitHub responde 404 (dic-2026); se usa el espejo [Aneeshers/tennis-sackmann-archive](https://huggingface.co/datasets/Aneeshers/tennis-sackmann-archive) | **CC BY-NC-SA 4.0** |

**Licencia de Sackmann**: uso **no comercial**, con atribución a Jeff Sackmann y bajo la misma
licencia. Por eso los datos crudos **no** están en `main`: el workflow `fetch-data` los guarda en la
rama `data` de este repo **privado**. No hagas público el repo ni vendas nada construido con esos
datos sin revisar la licencia.

El workflow `.github/workflows/fetch-data.yml` corre cada lunes (y a mano desde la pestaña Actions).

## Metodología

**Elo** (`elo.py`): estilo FiveThirtyEight, K = 250 / (partidos + 5)^0.4. Un Elo general y otro por
superficie (Hard, Clay, Grass; Carpet cuenta como Hard). Se guarda el rating **antes** de cada partido;
los walkovers no mueven el Elo.

**Modelo** (`model.py`): regresión logística sin intercepto (simétrica: P(A gana a B) = 1 − P(B gana a A))
con diferencia de Elo general, Elo de superficie, Elo × partido a 5 sets, experiencia (log de partidos)
y log del ranking.

**Backtest** (`backtest.py`): walk-forward. Para predecir el año Y se entrena solo con años < Y
(los 3 primeros años son calentamiento del Elo). Se reporta accuracy, log loss, Brier y tabla de
calibración, comparando con el mercado (Pinnacle sin margen).

**Apuestas simuladas**: se apuesta al lado con mayor EV = p × cuota − 1 si supera el umbral; stake
Kelly 1/4 con tope de 5% del bankroll; cuotas entre 1.01 y 10; ambos jugadores con ≥ 20 partidos.
Apuestas del mismo día usan el bankroll del inicio del día. Retiros se liquidan con el resultado oficial;
walkovers se anulan. Se prueba con tres cuotas: **promedio** (lo más parecido a Caliente u otra casa
típica), **Pinnacle** y **máxima** (siempre la mejor casa; optimista).

Advertencias: las cuotas son de cierre (en la práctica apuestas antes); Pinnacle dejó de aparecer en
tennis-data a mediados de enero de 2026.

## Resultados

### Precisión y calibración (Sackmann, prueba 2015–2026)

Reporte completo: [`reports/backtest_sackmann.md`](reports/backtest_sackmann.md).

| Tour | Partidos | Modelo: accuracy | Modelo: log loss | Elo puro: accuracy | Elo puro: log loss | Error de calibración |
|---|---|---|---|---|---|---|
| ATP | 31,864 | 66.2% | 0.607 | 65.6% | 0.620 | 2.0% |
| WTA | 29,784 | 65.5% | 0.619 | 64.8% | 0.627 | 1.6% |

Lectura: el modelo acierta al ganador ~2 de cada 3 partidos y sus probabilidades están bien
calibradas (cuando dice 70%, pasa ~70% de las veces). Tiene un ligero exceso de confianza en los
favoritos (dice 84%, pasa 81–82%); conviene tenerlo en cuenta antes de apostar a cuotas muy bajas.
Como referencia, los modelos Elo publicados suelen quedar en 64–67% de accuracy, y el mercado de
cierre (Pinnacle) suele estar algo mejor que eso.

### Apuestas contra cuotas históricas

_Pendiente_: necesita los Excel de tennis-data.co.uk. Con ellos, `tenis-picks backtest` genera
`reports/backtest.md` con log loss frente al mercado, la tabla de umbrales de EV por tipo de cuota,
ROI plano, ROI Kelly, bankroll final y máxima caída, año por año.

## Estructura

```
src/tenis_picks/
  config.py        rutas (data/, reports/) relativas al directorio actual
  fetch.py         descargas y conversión de Excel de tennis-data
  db.py            esquema SQLite
  ingest/          tennisdata.py (tabla matches) y sackmann.py (tabla sackmann_matches)
  elo.py           Elo general y por superficie
  model.py         features y regresión logística
  backtest.py      walk-forward, métricas, calibración y simulación de apuestas
  report.py        reporte Markdown
  predictor.py     predicción de partidos futuros + Kelly
  api.py           FastAPI
  cli.py           comando tenis-picks
tests/             pruebas con datos sintéticos
```

## Siguientes fases

- Unir cuotas de tennis-data con el histórico de Sackmann (más historia y estadísticas de saque).
- Modelo de puntos de saque/resto (probabilidad de juego, set y partido; mercados de handicap y totales).
- Cuotas actuales de Caliente y otras casas para detectar valor antes del partido.
- En vivo.
