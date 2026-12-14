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

Prueba walk-forward 2015–2026: cada año se predice solo con información anterior.

### 1. Precisión y calibración

| Fuente | Tour | Partidos | Modelo: accuracy / log loss | Elo puro: accuracy / log loss | Pinnacle sin margen: accuracy / log loss | Error de calibración |
|---|---|---|---|---|---|---|
| tennis-data (2010+) | ATP | 29,978 | 65.5% / 0.611 | 65.1% / 0.622 | **68.5% / 0.583** | 1.7% |
| tennis-data (2010+) | WTA | 28,161 | 64.8% / 0.622 | 64.5% / 0.629 | **67.4% / 0.595** | 0.8% |
| Sackmann (2000+) | ATP | 31,864 | 66.2% / 0.607 | 65.6% / 0.620 | – | 2.0% |
| Sackmann (2000+) | WTA | 29,784 | 65.5% / 0.619 | 64.8% / 0.627 | – | 1.6% |

(La comparación con Pinnacle usa solo los partidos que tienen su cuota, ~91%.)

- El modelo acierta ~2 de cada 3 partidos y está **bien calibrado**: cuando dice 70%, ocurre ~70%.
- La regresión logística mejora algo al Elo puro (log loss ~0.01 menor).
- **El mercado de cierre es claramente mejor** (3 puntos más de accuracy, log loss 0.03 menor).

### 2. Apuestas simuladas contra cuotas históricas

Kelly 1/4, tope 5% por apuesta. Detalle completo (por umbral, tipo de cuota y año) en
[`reports/backtest.md`](reports/backtest.md).

| Tour | Cuota usada | EV mínimo | Apuestas | Acierto | ROI apuesta fija | Bankroll final |
|---|---|---|---|---|---|---|
| ATP | promedio (≈ Caliente) | 5% | 12,918 | 35.5% | **−12.4%** | quiebra |
| ATP | Pinnacle | 5% | 14,321 | 36.8% | −7.0% | quiebra |
| ATP | máxima del mercado | 5% | 17,507 | 38.3% | −3.2% | quiebra |
| WTA | promedio (≈ Caliente) | 5% | 12,151 | 35.1% | **−12.4%** | quiebra |
| WTA | Pinnacle | 5% | 13,444 | 37.4% | −4.8% | quiebra |
| WTA | máxima del mercado | 5% | 16,639 | 38.2% | −2.6% | quiebra |

Limitando a cuotas ≤ 1.6, ≤ 2.0 o ≤ 2.5 el resultado sigue negativo (−8% a −9% con cuota promedio,
−1% a −4% con la máxima).

**Conclusión honesta de la Fase 1**: un modelo basado solo en Elo y ranking **no le gana al mercado**.
Casi todo el "valor" que encuentra son errores del propio modelo (sobre todo apuestas a no favoritos,
cuota media ~3), y apostar con cuota promedio de una casa típica pierde ~12% de lo apostado. Sirve como
base sólida y bien calibrada para las fases siguientes, **no** para apostar todavía. Para tener ventaja
real hacen falta información que el mercado pondere mal (estadísticas de saque/resto, fatiga, lesiones,
cuotas de apertura en lugar de cierre) y buscar siempre la mejor cuota entre casas.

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

- Combinar modelo y mercado (usar la probabilidad del mercado como feature y apostar solo donde el modelo aporta).
- Unir cuotas de tennis-data con el histórico de Sackmann (más historia y estadísticas de saque).
- Modelo de puntos de saque/resto (probabilidad de juego, set y partido; mercados de handicap y totales).
- Cuotas actuales de Caliente y otras casas para detectar valor antes del partido.
- En vivo.
