# Fase 2: ¿se le puede ganar al mercado?

Generado con `tenis-picks fase2`. Metodología y conclusiones en el README.

## ATP (prueba 2016–2025, 24,758 partidos con cuota)

### A. ¿Mejora el modelo por sí solo? (sin usar cuotas)

|  | n | accuracy | log_loss | brier |
|---|---|---|---|---|
| Fase 1 (Elo + ranking) | 24,758 | 65.1% | 0.6143 | 0.2136 |
| + saque/resto | 24,758 | 65.8% | 0.6098 | 0.2116 |
| + contexto | 24,758 | 66.1% | 0.6084 | 0.2110 |
| Mercado (cuota promedio sin margen) | 24,758 | 68.3% | 0.5866 | 0.2016 |

Coeficientes del modelo con contexto (último año; positivo = ayuda al jugador 1): `x_mod=+0.548, x_pts=+0.266, x_pts_low=-0.130, c_rest=-0.063, c_layoff=-0.107, c_prev_ret=-0.133, c_tz=-0.023, c_m14=+0.035, c_sets3=-0.034, c_h2h=+0.216, c_home=+0.060`

### B. Modelo + mercado (la cuota como feature)

La mejora de log loss es contra el mercado recalibrado (IC 95% por bootstrap). Si el intervalo incluye 0, la mejora no es distinguible del azar.

| modelo | accuracy | log_loss | mejora log loss vs mercado |
|---|---|---|---|
| Mercado solo (recalibrado) | 68.3% | 0.5864 | +0.00000 (+0.00000 a +0.00000) |
| Paso 1: mercado + modelo Elo | 68.3% | 0.5862 | +0.00024 (+0.00007 a +0.00041) |
| Paso 2: + saque/resto (punto a punto) | 68.3% | 0.5862 | +0.00020 (-0.00003 a +0.00042) |
| Paso 3: + contexto | 68.3% | 0.5863 | +0.00006 (-0.00032 a +0.00042) |

Coeficientes (último año): **Mercado solo (recalibrado)**: `x_mkt=+1.096`; **Paso 1: mercado + modelo Elo**: `x_mkt=+1.192, x_mod=-0.108`; **Paso 2: + saque/resto (punto a punto)**: `x_mkt=+1.177, x_mod=-0.129, x_pts=+0.025, x_pts_low=-0.008`; **Paso 3: + contexto**: `x_mkt=+1.175, x_mod=-0.138, x_pts=+0.028, x_pts_low=-0.018, c_rest=-0.004, c_layoff=-0.066, c_prev_ret=+0.043, c_tz=-0.004, c_m14=+0.006, c_sets3=+0.007, c_h2h=+0.039, c_home=-0.049`

### C. Apuestas simuladas por paso (Kelly 1/4, tope 5%, cuotas 1.01–10)

ROI fijo = ganancia por unidad apostando siempre lo mismo. IC 95% remuestreando días.

**Mercado solo (recalibrado)**

| cuota | EV mínimo | apuestas | acierto | cuota media | ROI fijo (IC 95%) | bankroll final (Kelly 1/4) | años con ROI > 0 |
|---|---|---|---|---|---|---|---|
| promedio (≈ Caliente) | 2% | 6 | 66.7% | 2.20 | -2.5% (- a -) | 0.96 | 4/6 |
| promedio (≈ Caliente) | 5% | 5 | 60.0% | 2.38 | -9.4% (- a -) | 0.95 | 3/5 |
| Bet365 (casa blanda) | 2% | 87 | 46.0% | 3.03 | +14.7% (-17.0% a +48.6%) | 1.38 | 5/10 |
| Bet365 (casa blanda) | 5% | 34 | 58.8% | 3.25 | +64.3% (+3.2% a +138.2%) | 1.42 | 7/9 |
| Pinnacle (≈ Matchbook) | 2% | 1245 | 49.8% | 2.46 | -2.2% (-8.2% a +4.4%) | 1.01 | 5/10 |
| Pinnacle (≈ Matchbook) | 5% | 211 | 41.2% | 3.38 | +1.4% (-18.8% a +20.5%) | 1.23 | 6/10 |
| mejor de Pinnacle y Bet365 | 2% | 1305 | 49.5% | 2.50 | -1.3% (-7.5% a +5.0%) | 1.23 | 5/10 |
| mejor de Pinnacle y Bet365 | 5% | 229 | 42.8% | 3.38 | +9.8% (-9.3% a +30.7%) | 1.55 | 6/10 |
| máxima del mercado (optimista) | 2% | 4789 | 54.8% | 2.30 | +4.5% (+1.3% a +7.6%) | 18.25 | 8/10 |
| máxima del mercado (optimista) | 5% | 1056 | 45.9% | 3.04 | +11.2% (+2.4% a +20.2%) | 5.85 | 5/10 |

**Paso 1: mercado + modelo Elo**

| cuota | EV mínimo | apuestas | acierto | cuota media | ROI fijo (IC 95%) | bankroll final (Kelly 1/4) | años con ROI > 0 |
|---|---|---|---|---|---|---|---|
| promedio (≈ Caliente) | 2% | 7 | 71.4% | 2.09 | +3.4% (- a -) | 0.97 | 5/7 |
| promedio (≈ Caliente) | 5% | 5 | 60.0% | 2.38 | -9.4% (- a -) | 0.95 | 3/5 |
| Bet365 (casa blanda) | 2% | 154 | 49.4% | 2.70 | +10.2% (-11.1% a +35.2%) | 1.43 | 4/10 |
| Bet365 (casa blanda) | 5% | 43 | 51.2% | 3.31 | +43.0% (-9.5% a +102.4%) | 1.43 | 7/10 |
| Pinnacle (≈ Matchbook) | 2% | 1643 | 51.2% | 2.40 | -0.7% (-6.2% a +5.1%) | 1.11 | 5/10 |
| Pinnacle (≈ Matchbook) | 5% | 286 | 42.3% | 3.27 | +0.9% (-14.6% a +17.7%) | 1.34 | 5/10 |
| mejor de Pinnacle y Bet365 | 2% | 1752 | 51.0% | 2.42 | -0.0% (-5.3% a +5.7%) | 1.35 | 5/10 |
| mejor de Pinnacle y Bet365 | 5% | 312 | 42.9% | 3.28 | +6.3% (-9.3% a +23.6%) | 1.70 | 6/10 |
| máxima del mercado (optimista) | 2% | 5846 | 55.8% | 2.25 | +5.7% (+2.8% a +8.7%) | 45.58 | 10/10 |
| máxima del mercado (optimista) | 5% | 1329 | 46.5% | 2.94 | +8.4% (+1.1% a +16.1%) | 7.42 | 7/10 |

**Paso 2: + saque/resto (punto a punto)**

| cuota | EV mínimo | apuestas | acierto | cuota media | ROI fijo (IC 95%) | bankroll final (Kelly 1/4) | años con ROI > 0 |
|---|---|---|---|---|---|---|---|
| promedio (≈ Caliente) | 2% | 11 | 63.6% | 2.06 | +1.9% (-47.7% a +49.3%) | 0.97 | 5/7 |
| promedio (≈ Caliente) | 5% | 5 | 60.0% | 2.38 | -9.4% (- a -) | 0.96 | 3/5 |
| Bet365 (casa blanda) | 2% | 238 | 50.8% | 2.59 | +8.6% (-7.1% a +26.2%) | 1.53 | 7/10 |
| Bet365 (casa blanda) | 5% | 57 | 43.9% | 3.35 | +26.8% (-16.0% a +76.3%) | 1.38 | 6/10 |
| Pinnacle (≈ Matchbook) | 2% | 1914 | 50.9% | 2.34 | -2.2% (-7.2% a +3.2%) | 0.83 | 5/10 |
| Pinnacle (≈ Matchbook) | 5% | 344 | 41.6% | 3.26 | +0.3% (-14.1% a +15.4%) | 1.29 | 5/10 |
| mejor de Pinnacle y Bet365 | 2% | 2102 | 50.9% | 2.37 | -1.0% (-6.0% a +4.0%) | 1.10 | 6/10 |
| mejor de Pinnacle y Bet365 | 5% | 382 | 41.6% | 3.28 | +4.5% (-9.9% a +19.8%) | 1.61 | 6/10 |
| máxima del mercado (optimista) | 2% | 6585 | 55.5% | 2.23 | +4.3% (+1.5% a +6.9%) | 42.42 | 9/10 |
| máxima del mercado (optimista) | 5% | 1537 | 47.2% | 2.91 | +11.3% (+4.4% a +18.5%) | 12.38 | 9/10 |

**Paso 3: + contexto**

| cuota | EV mínimo | apuestas | acierto | cuota media | ROI fijo (IC 95%) | bankroll final (Kelly 1/4) | años con ROI > 0 |
|---|---|---|---|---|---|---|---|
| promedio (≈ Caliente) | 2% | 214 | 50.0% | 1.93 | -11.1% (-23.7% a +1.3%) | 0.75 | 2/10 |
| promedio (≈ Caliente) | 5% | 20 | 45.0% | 2.34 | -22.6% (-61.2% a +17.5%) | 0.94 | 3/9 |
| Bet365 (casa blanda) | 2% | 644 | 49.5% | 2.44 | +5.2% (-4.0% a +14.6%) | 1.53 | 7/10 |
| Bet365 (casa blanda) | 5% | 142 | 45.8% | 3.09 | +18.2% (-7.3% a +44.1%) | 1.48 | 7/10 |
| Pinnacle (≈ Matchbook) | 2% | 3378 | 49.9% | 2.39 | -2.4% (-6.6% a +1.6%) | 0.42 | 3/10 |
| Pinnacle (≈ Matchbook) | 5% | 871 | 42.6% | 2.99 | +1.3% (-9.2% a +11.7%) | 1.20 | 6/10 |
| mejor de Pinnacle y Bet365 | 2% | 3708 | 49.8% | 2.41 | -1.3% (-5.2% a +2.6%) | 0.62 | 2/10 |
| mejor de Pinnacle y Bet365 | 5% | 965 | 43.0% | 3.00 | +3.9% (-5.3% a +13.8%) | 1.55 | 7/10 |
| máxima del mercado (optimista) | 2% | 8628 | 53.7% | 2.31 | +3.7% (+1.2% a +6.3%) | 20.79 | 8/10 |
| máxima del mercado (optimista) | 5% | 2707 | 47.1% | 2.77 | +7.9% (+2.4% a +13.4%) | 8.69 | 9/10 |

### D. Estrategia sin modelo: precio justo de Pinnacle, apostar en otra casa

Probabilidad = Pinnacle sin margen; se apuesta en Bet365 o al promedio cuando pagan más que eso.

| cuota | EV mínimo | apuestas | acierto | cuota media | ROI fijo (IC 95%) | bankroll final (Kelly 1/4) | años con ROI > 0 |
|---|---|---|---|---|---|---|---|
| Bet365 (casa blanda) | 0% | 2574 | 42.4% | 2.93 | +3.8% (-1.8% a +9.6%) | 1.86 | 6/10 |
| Bet365 (casa blanda) | 2% | 1121 | 38.1% | 3.40 | +11.1% (+1.5% a +21.0%) | 1.80 | 8/10 |
| Bet365 (casa blanda) | 5% | 384 | 31.2% | 3.95 | +9.5% (-8.0% a +29.1%) | 1.18 | 6/10 |
| promedio (≈ Caliente) | 0% | 598 | 45.5% | 2.62 | +0.7% (-9.2% a +10.7%) | 1.01 | 4/10 |
| promedio (≈ Caliente) | 2% | 192 | 40.1% | 3.14 | +1.8% (-18.5% a +21.2%) | 1.01 | 6/10 |
| promedio (≈ Caliente) | 5% | 57 | 33.3% | 4.06 | +2.7% (-38.9% a +46.8%) | 1.01 | 3/10 |

### E. Juegos totales con el modelo punto a punto (partidos a 3 sets, línea 22.5)

14,292 partidos. Juegos esperados 24.6 vs reales 23.7; correlación 0.15.

| rango | n | prob_media | frecuencia_real |
|---|---|---|---|
| (0.0, 0.3] | 722 | 21.1% | 33.7% |
| (0.3, 0.4] | 1,000 | 35.5% | 40.4% |
| (0.4, 0.5] | 2,166 | 45.6% | 44.9% |
| (0.5, 0.6] | 6,264 | 56.0% | 47.4% |
| (0.6, 0.7] | 3,754 | 63.1% | 52.5% |
| (0.7, 1.0] | 386 | 74.6% | 64.5% |

## WTA (prueba 2016–2025, 23,122 partidos con cuota)

### A. ¿Mejora el modelo por sí solo? (sin usar cuotas)

|  | n | accuracy | log_loss | brier |
|---|---|---|---|---|
| Fase 1 (Elo + ranking) | 23,122 | 64.7% | 0.6231 | 0.2172 |
| + saque/resto | 23,122 | 65.1% | 0.6193 | 0.2155 |
| + contexto | 23,122 | 65.5% | 0.6171 | 0.2145 |
| Mercado (cuota promedio sin margen) | 23,122 | 67.4% | 0.5956 | 0.2053 |

Coeficientes del modelo con contexto (último año; positivo = ayuda al jugador 1): `x_mod=+0.505, x_pts=+0.236, x_pts_low=-0.080, c_rest=-0.034, c_layoff=-0.187, c_prev_ret=-0.149, c_tz=-0.035, c_m14=+0.065, c_sets3=-0.040, c_h2h=+0.076, c_home=+0.008`

### B. Modelo + mercado (la cuota como feature)

La mejora de log loss es contra el mercado recalibrado (IC 95% por bootstrap). Si el intervalo incluye 0, la mejora no es distinguible del azar.

| modelo | accuracy | log_loss | mejora log loss vs mercado |
|---|---|---|---|
| Mercado solo (recalibrado) | 67.4% | 0.5951 | +0.00000 (+0.00000 a +0.00000) |
| Paso 1: mercado + modelo Elo | 67.5% | 0.5948 | +0.00030 (-0.00003 a +0.00060) |
| Paso 2: + saque/resto (punto a punto) | 67.5% | 0.5948 | +0.00032 (-0.00001 a +0.00064) |
| Paso 3: + contexto | 67.4% | 0.5949 | +0.00023 (-0.00020 a +0.00065) |

Coeficientes (último año): **Mercado solo (recalibrado)**: `x_mkt=+1.092`; **Paso 1: mercado + modelo Elo**: `x_mkt=+1.199, x_mod=-0.128`; **Paso 2: + saque/resto (punto a punto)**: `x_mkt=+1.187, x_mod=-0.157, x_pts=+0.016, x_pts_low=+0.015`; **Paso 3: + contexto**: `x_mkt=+1.171, x_mod=-0.163, x_pts=+0.023, x_pts_low=+0.006, c_rest=+0.030, c_layoff=-0.085, c_prev_ret=-0.040, c_tz=-0.017, c_m14=+0.028, c_sets3=-0.008, c_h2h=-0.101, c_home=+0.009`

### C. Apuestas simuladas por paso (Kelly 1/4, tope 5%, cuotas 1.01–10)

ROI fijo = ganancia por unidad apostando siempre lo mismo. IC 95% remuestreando días.

**Mercado solo (recalibrado)**

| cuota | EV mínimo | apuestas | acierto | cuota media | ROI fijo (IC 95%) | bankroll final (Kelly 1/4) | años con ROI > 0 |
|---|---|---|---|---|---|---|---|
| promedio (≈ Caliente) | 2% | 3 | 66.7% | 1.47 | +0.0% (- a -) | 0.98 | 2/3 |
| promedio (≈ Caliente) | 5% | 2 | 50.0% | 1.40 | -30.0% (- a -) | 0.97 | 1/2 |
| Bet365 (casa blanda) | 2% | 115 | 36.5% | 3.40 | +0.6% (-27.8% a +31.5%) | 1.25 | 6/10 |
| Bet365 (casa blanda) | 5% | 44 | 36.4% | 3.65 | +13.9% (-37.9% a +72.8%) | 1.32 | 5/10 |
| Pinnacle (≈ Matchbook) | 2% | 1342 | 37.1% | 3.35 | -4.7% (-12.7% a +3.0%) | 0.81 | 3/10 |
| Pinnacle (≈ Matchbook) | 5% | 334 | 29.3% | 4.36 | +2.3% (-16.6% a +22.2%) | 0.99 | 5/10 |
| mejor de Pinnacle y Bet365 | 2% | 1431 | 37.0% | 3.36 | -4.5% (-11.9% a +3.3%) | 1.09 | 3/10 |
| mejor de Pinnacle y Bet365 | 5% | 370 | 30.3% | 4.30 | +4.5% (-12.9% a +22.7%) | 1.36 | 6/10 |
| máxima del mercado (optimista) | 2% | 4532 | 42.9% | 2.98 | -1.0% (-4.9% a +3.0%) | 0.94 | 5/10 |
| máxima del mercado (optimista) | 5% | 1411 | 36.1% | 3.62 | -1.7% (-10.0% a +6.9%) | 1.02 | 4/10 |

**Paso 1: mercado + modelo Elo**

| cuota | EV mínimo | apuestas | acierto | cuota media | ROI fijo (IC 95%) | bankroll final (Kelly 1/4) | años con ROI > 0 |
|---|---|---|---|---|---|---|---|
| promedio (≈ Caliente) | 2% | 54 | 51.9% | 2.36 | +6.4% (-19.9% a +34.7%) | 1.02 | 5/9 |
| promedio (≈ Caliente) | 5% | 10 | 60.0% | 2.58 | +35.7% (-40.4% a +121.0%) | 1.03 | 3/4 |
| Bet365 (casa blanda) | 2% | 424 | 47.6% | 2.84 | +8.3% (-3.8% a +21.7%) | 1.90 | 6/10 |
| Bet365 (casa blanda) | 5% | 104 | 40.4% | 3.41 | +23.2% (-10.9% a +60.6%) | 1.44 | 6/10 |
| Pinnacle (≈ Matchbook) | 2% | 2565 | 43.5% | 2.95 | +1.8% (-3.3% a +7.1%) | 1.67 | 5/10 |
| Pinnacle (≈ Matchbook) | 5% | 765 | 34.4% | 3.76 | +2.4% (-8.6% a +14.1%) | 0.99 | 4/10 |
| mejor de Pinnacle y Bet365 | 2% | 2857 | 44.1% | 2.93 | +2.6% (-2.6% a +7.7%) | 3.26 | 6/10 |
| mejor de Pinnacle y Bet365 | 5% | 842 | 35.2% | 3.73 | +5.1% (-5.7% a +16.1%) | 1.52 | 5/10 |
| máxima del mercado (optimista) | 2% | 7365 | 47.0% | 2.71 | +2.3% (-0.7% a +5.4%) | 12.19 | 6/10 |
| máxima del mercado (optimista) | 5% | 2564 | 40.4% | 3.28 | +4.8% (-1.1% a +10.8%) | 4.21 | 8/10 |

**Paso 2: + saque/resto (punto a punto)**

| cuota | EV mínimo | apuestas | acierto | cuota media | ROI fijo (IC 95%) | bankroll final (Kelly 1/4) | años con ROI > 0 |
|---|---|---|---|---|---|---|---|
| promedio (≈ Caliente) | 2% | 69 | 50.7% | 2.26 | +3.3% (-22.3% a +27.3%) | 1.00 | 5/9 |
| promedio (≈ Caliente) | 5% | 11 | 54.5% | 2.86 | +23.4% (-50.9% a +103.5%) | 1.03 | 3/5 |
| Bet365 (casa blanda) | 2% | 446 | 44.8% | 2.88 | +1.7% (-10.8% a +14.7%) | 1.81 | 4/10 |
| Bet365 (casa blanda) | 5% | 112 | 40.2% | 3.31 | +15.9% (-13.1% a +49.5%) | 1.49 | 5/10 |
| Pinnacle (≈ Matchbook) | 2% | 2682 | 43.0% | 2.98 | +2.0% (-3.6% a +7.2%) | 1.51 | 6/10 |
| Pinnacle (≈ Matchbook) | 5% | 808 | 34.9% | 3.79 | +3.7% (-7.4% a +14.3%) | 1.09 | 4/10 |
| mejor de Pinnacle y Bet365 | 2% | 2981 | 43.3% | 2.96 | +1.7% (-3.3% a +6.8%) | 2.80 | 4/10 |
| mejor de Pinnacle y Bet365 | 5% | 888 | 35.7% | 3.75 | +6.2% (-4.4% a +17.4%) | 1.74 | 5/10 |
| máxima del mercado (optimista) | 2% | 7453 | 46.6% | 2.72 | +1.7% (-1.3% a +4.7%) | 9.68 | 7/10 |
| máxima del mercado (optimista) | 5% | 2634 | 39.3% | 3.33 | +1.9% (-3.7% a +7.6%) | 2.78 | 5/10 |

**Paso 3: + contexto**

| cuota | EV mínimo | apuestas | acierto | cuota media | ROI fijo (IC 95%) | bankroll final (Kelly 1/4) | años con ROI > 0 |
|---|---|---|---|---|---|---|---|
| promedio (≈ Caliente) | 2% | 416 | 46.6% | 2.39 | -4.2% (-14.7% a +6.1%) | 0.96 | 3/10 |
| promedio (≈ Caliente) | 5% | 64 | 34.4% | 2.74 | -21.9% (-48.1% a +3.8%) | 0.87 | 2/10 |
| Bet365 (casa blanda) | 2% | 1075 | 44.2% | 2.77 | +1.3% (-6.4% a +8.9%) | 1.60 | 4/10 |
| Bet365 (casa blanda) | 5% | 304 | 33.6% | 3.27 | -6.3% (-23.1% a +11.8%) | 1.08 | 4/10 |
| Pinnacle (≈ Matchbook) | 2% | 3969 | 44.5% | 2.81 | +1.9% (-2.0% a +6.0%) | 1.28 | 7/10 |
| Pinnacle (≈ Matchbook) | 5% | 1404 | 36.5% | 3.46 | -1.0% (-8.1% a +7.5%) | 0.92 | 4/10 |
| mejor de Pinnacle y Bet365 | 2% | 4446 | 44.4% | 2.80 | +1.1% (-2.7% a +5.0%) | 1.86 | 6/10 |
| mejor de Pinnacle y Bet365 | 5% | 1554 | 36.2% | 3.44 | -1.8% (-9.6% a +5.7%) | 1.15 | 5/10 |
| máxima del mercado (optimista) | 2% | 8975 | 47.5% | 2.65 | +2.7% (-0.0% a +5.2%) | 17.97 | 9/10 |
| máxima del mercado (optimista) | 5% | 3790 | 41.5% | 3.08 | +2.4% (-2.1% a +6.9%) | 7.17 | 7/10 |

### D. Estrategia sin modelo: precio justo de Pinnacle, apostar en otra casa

Probabilidad = Pinnacle sin margen; se apuesta en Bet365 o al promedio cuando pagan más que eso.

| cuota | EV mínimo | apuestas | acierto | cuota media | ROI fijo (IC 95%) | bankroll final (Kelly 1/4) | años con ROI > 0 |
|---|---|---|---|---|---|---|---|
| Bet365 (casa blanda) | 0% | 2485 | 40.6% | 2.89 | -2.1% (-7.3% a +3.3%) | 0.95 | 4/10 |
| Bet365 (casa blanda) | 2% | 1133 | 35.1% | 3.29 | -1.9% (-10.4% a +6.9%) | 1.02 | 5/10 |
| Bet365 (casa blanda) | 5% | 431 | 31.1% | 3.85 | +0.1% (-16.2% a +17.1%) | 1.06 | 8/10 |
| promedio (≈ Caliente) | 0% | 611 | 46.2% | 2.65 | +5.7% (-3.9% a +15.7%) | 1.56 | 6/10 |
| promedio (≈ Caliente) | 2% | 221 | 39.4% | 3.07 | +2.3% (-16.0% a +20.9%) | 1.52 | 6/10 |
| promedio (≈ Caliente) | 5% | 74 | 40.5% | 3.35 | +11.9% (-21.2% a +44.3%) | 1.54 | 5/10 |

### E. Juegos totales con el modelo punto a punto (partidos a 3 sets, línea 22.5)

16,012 partidos. Juegos esperados 23.1 vs reales 22.0; correlación 0.12.

| rango | n | prob_media | frecuencia_real |
|---|---|---|---|
| (0.0, 0.3] | 1,788 | 20.8% | 29.7% |
| (0.3, 0.4] | 2,065 | 35.5% | 36.3% |
| (0.4, 0.5] | 3,792 | 45.6% | 37.9% |
| (0.5, 0.6] | 8,262 | 54.7% | 42.2% |
| (0.6, 0.7] | 105 | 61.2% | 52.4% |
