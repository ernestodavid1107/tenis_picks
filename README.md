# tenis_picks

Sistema de estadísticas y probabilidades de tenis (ATP y WTA) para encontrar apuestas con valor.
**Fase 1**: histórico → base SQLite → Elo general y por superficie → probabilidad de victoria
pre-partido → backtest de calibración y de apuestas simuladas (EV+ con Kelly fraccional).
**Fase 2**: modelo combinado con el mercado, saque/resto de Sackmann con modelo punto a punto y
contexto (fatiga, viajes, regreso, H2H), cada paso con el mismo backtest ([resultados](#fase-2-se-le-puede-ganar-al-mercado)).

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

# 4b. Fase 2 -> reports/fase2.md (necesita tennis-data y Sackmann en la base; ~1 min)
tenis-picks fase2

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

## Fase 2: ¿se le puede ganar al mercado?

Mismo backtest walk-forward para cada paso, **prueba 2016–2025** (2026 queda fuera: Pinnacle
desaparece de tennis-data en enero y el espejo de Sackmann termina en mayo). Detalle completo en
[`reports/fase2.md`](reports/fase2.md).

### Qué se construyó

- **Unión tennis-data ↔ Sackmann** (`link.py`): por apellido, inicial y fecha (el partido de
  tennis-data cae entre el inicio del torneo de Sackmann y 20 días después). Se unen el **99.7%** de
  los partidos ATP y el **96–99%** de los WTA de 2010–2025. De paso unifica variantes de nombre
  ("Lu J.J" / "Lu Jing-Jing").
- **Paso 1, modelo + mercado** (`market.py`): regresión logística con `logit(p_mercado)` (cuota
  promedio sin margen) y `logit(p_modelo Fase 1)` como features; se apuesta solo si la
  probabilidad combinada da EV positivo.
- **Paso 2, saque/resto** (`serve.py`): ratings de saque y resto tipo Elo sobre % de puntos ganados
  (P(i gana punto al saque vs j) = base + saque_i − resto_j), actualizados torneo a torneo desde 2000.
  Con eso, **modelo punto a punto** (Markov: punto → juego → tie-break → set → partido) que da la
  probabilidad de ganar y la distribución completa de juegos (base para handicap y totales).
- **Paso 3, contexto** (`features.py`, `locations.py`): días de descanso, ausencia > 45 días
  (regreso de lesión), retiro en su partido anterior, partidos en 14 días y sets en 3 días (fatiga),
  cambio de huso horario desde el torneo anterior (viaje), jugar en su país y H2H.

### Resultados

**A. El modelo por sí solo sí mejora** (sin usar cuotas):

| Tour | Fase 1 | + saque/resto | + contexto | Mercado |
|---|---|---|---|---|
| ATP accuracy / log loss | 65.1% / 0.614 | 65.8% / 0.610 | 66.1% / 0.608 | **68.3% / 0.587** |
| WTA accuracy / log loss | 64.7% / 0.623 | 65.1% / 0.619 | 65.5% / 0.617 | **67.4% / 0.596** |

El contexto tiene efectos con sentido y consistentes en ATP y WTA: volver de una ausencia larga,
haberse retirado en el partido anterior y un viaje con cambio de huso horario restan; el H2H suma.
Pero la distancia con el mercado sigue siendo grande.

**B. Combinado con el mercado, casi no aporta.** La mejora de log loss sobre el mercado es
≤ 0.0003 en los tres pasos y solo el paso 1 en ATP tiene un intervalo de confianza que excluye 0.
El coeficiente del mercado sale ~1.1–1.2 (los favoritos ganan algo más de lo que dice la cuota
sin margen: sesgo favorito–no favorito) y el del Elo sale **negativo**: el mercado ya incorpora
todo lo que sabe el Elo. El saque/resto y el contexto tampoco añaden información que la cuota de
cierre no tenga.

**C. Apuestas** (ROI con apuesta fija, EV ≥ 2%, paso 3; IC 95% en el reporte):

| Cuota usada | ATP | WTA |
|---|---|---|
| promedio (≈ Caliente) | −11.1% (214 apuestas) | −4.2% (416) |
| Pinnacle (≈ Matchbook) | −2.4% (3,378) | +1.9% (3,969), IC incluye 0 |
| mejor de Pinnacle y Bet365 | −1.3% | +1.1%, IC incluye 0 |
| máxima del mercado | +3.7%, IC +1% a +6% | +2.7%, IC incluye 0 |

Con la cuota máxima sale positivo **incluso con el mercado solo, sin modelo** (+4.5% ATP): esa
ganancia viene de conseguir el mejor precio entre decenas de casas (incluidas cuotas desfasadas),
no del modelo, y no es algo que puedas replicar con 5 cuentas.

**D. Sin modelo, "precio justo de Pinnacle y apostar donde pagan más"**: en ATP, apostando en Bet365
cuando paga ≥ 2% sobre el precio justo de Pinnacle: +11.1% (1,121 apuestas en 10 años, IC +1.5% a
+21%, 8 de 10 años positivos). En WTA no funciona (−1.9%). Es el único resultado positivo con
cuotas realistas, pero es débil: probé muchas combinaciones y una puede salir positiva por azar, las
dos cuotas son de cierre tomadas quizá a horas distintas, y las casas blandas limitan a quien gana.

**E. Juegos totales**: el modelo punto a punto ordena bien (cuando da más probabilidad de over 22.5,
hay más overs) pero sobreestima ~1 juego y es demasiado confiado. No hay cuotas históricas de
handicap/totales para medir ROI.

### Conclusión honesta de la Fase 2

**No encontré ventaja real contra el mercado con estos datos.** Las tres mejoras hacen al modelo
mejor por sí solo, pero la cuota de cierre ya contiene esa información, y con el margen de una casa
como Caliente (la cuota promedio del mercado lleva ~5.5%) apostar pierde. Lo único que se acerca a ganar es **el precio**:
apostar solo cuando una casa paga más que el precio justo de una casa sharp (Pinnacle o un exchange
como Matchbook), y aun eso tiene evidencia débil.

Lo que tendría más probabilidades de servir a partir de aquí:
1. **Cuotas en vivo de Caliente y de un sharp** (Pinnacle o Matchbook/Betfair) para detectar cuando
   Caliente paga de más, y registrar el *closing line value* (si tu cuota supera a la de cierre) para
   validar con apuestas reales, en pocas semanas, si hay ventaja.
2. **Cuotas de apertura** en lugar de cierre: la información (saque, fatiga, lesiones) puede tener
   valor antes de que el mercado la absorba; con cuotas de cierre no se puede medir.
3. **Mercados menos eficientes** (handicap/totales de juegos, challengers, ITF), donde el modelo
   punto a punto podría aportar, pero hace falta un histórico de esas cuotas para probarlo.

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
  link.py          unión tennis-data <-> Sackmann (nombres y partidos)
  serve.py         ratings de saque/resto y modelo punto a punto (juego, set, partido, juegos totales)
  locations.py     ciudad de torneo -> país y longitud (viajes, jugar en casa)
  features.py      features de Fase 2 (saque/resto y contexto) sin fuga de datos
  market.py        modelo combinado con el mercado, backtest con intervalos de confianza
  fase2.py         reporte reports/fase2.md
  predictor.py     predicción de partidos futuros + Kelly
  api.py           FastAPI
  cli.py           comando tenis-picks
tests/             pruebas con datos sintéticos
```

## Siguientes fases

- Cuotas actuales de Caliente y de un sharp (Pinnacle o Matchbook) para detectar cuando Caliente paga
  más que el precio justo, y seguimiento del closing line value.
- Calibrar el modelo punto a punto de juegos totales y handicap, y conseguir cuotas históricas de esos mercados.
- En vivo.
