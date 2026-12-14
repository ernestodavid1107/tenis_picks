# Resultados del backtest (fuente: tennisdata)

Generado con `tenis-picks backtest`. Ver README para la metodología.

## ATP (prueba 2015–2026, 29,978 partidos)

### Precisión de las probabilidades

Log loss y Brier: más bajo es mejor. El mercado (Pinnacle sin margen) es la vara a vencer.

|  | n | accuracy | log_loss | brier |
|---|---|---|---|---|
| modelo (logística) | 29,978 | 65.5% | 0.6111 | 0.2122 |
| Elo puro | 29,978 | 65.1% | 0.6218 | 0.2162 |
| modelo (partidos con cuota PS) | 27,251 | 65.5% | 0.6110 | 0.2122 |
| mercado Pinnacle sin margen | 27,251 | 68.5% | 0.5827 | 0.2001 |

### Calibración del modelo (error medio de calibración: 1.66%)

| rango | n | prob_media | frecuencia_real | error |
|---|---|---|---|---|
| 0%-10% | 1,276 | 6.4% | 7.1% | 0.7% |
| 10%-20% | 3,480 | 15.7% | 17.9% | 2.2% |
| 20%-30% | 6,507 | 25.4% | 26.2% | 0.8% |
| 30%-40% | 8,690 | 35.2% | 37.0% | 1.8% |
| 40%-50% | 10,025 | 45.1% | 47.1% | 2.0% |
| 50%-60% | 10,025 | 54.9% | 52.9% | -2.0% |
| 60%-70% | 8,690 | 64.8% | 63.0% | -1.8% |
| 70%-80% | 6,507 | 74.6% | 73.8% | -0.8% |
| 80%-90% | 3,480 | 84.3% | 82.1% | -2.2% |
| 90%-100% | 1,276 | 93.6% | 92.9% | -0.7% |

### Apuestas simuladas (Kelly 1/4, tope 5% por apuesta, cuotas 1.01–10, ambos jugadores con ≥20 partidos)

`flat_roi` = ganancia por unidad apostando siempre lo mismo. `final_bankroll` = bankroll final partiendo de 1.0.

| book | min_edge | bets | hit_rate | avg_odds | flat_roi | kelly_roi | final_bankroll | max_drawdown |
|---|---|---|---|---|---|---|---|---|
| avg | 2.0% | 15,317 | 37.8% | 2.9444 | -11.7% | -15.9% | 0.0000 | 100.0% |
| avg | 5.0% | 12,918 | 35.5% | 3.0802 | -12.4% | -14.9% | 0.0000 | 100.0% |
| avg | 10.0% | 9,792 | 32.5% | 3.2891 | -13.7% | -16.5% | 0.0000 | 100.0% |
| ps | 2.0% | 16,653 | 39.1% | 3.0299 | -6.4% | -9.7% | 0.0000 | 100.0% |
| ps | 5.0% | 14,321 | 36.8% | 3.1740 | -7.0% | -10.5% | 0.0000 | 100.0% |
| ps | 10.0% | 11,157 | 33.5% | 3.4089 | -8.1% | -10.7% | 0.0000 | 100.0% |
| max | 2.0% | 20,228 | 40.6% | 3.0197 | -2.7% | -7.8% | 0.0000 | 100.0% |
| max | 5.0% | 17,507 | 38.3% | 3.1557 | -3.2% | -8.2% | 0.0000 | 100.0% |
| max | 10.0% | 13,841 | 35.2% | 3.3828 | -3.6% | -8.9% | 0.0000 | 100.0% |

### Por año (configuración base: cuota promedio, EV ≥ 5%)

| year | bets | hit_rate | flat_roi | pnl_kelly |
|---|---|---|---|---|
| 2015 | 1,171 | 34.2% | -13.2% | -0.9911 |
| 2016 | 1,062 | 32.6% | -16.7% | -0.0089 |
| 2017 | 1,120 | 38.8% | -8.7% | -0.0000 |
| 2018 | 1,156 | 36.0% | -17.1% | -0.0000 |
| 2019 | 1,166 | 37.3% | -8.3% | -0.0000 |
| 2020 | 605 | 36.0% | -13.5% | -0.0000 |
| 2021 | 1,119 | 35.7% | -4.1% | -0.0000 |
| 2022 | 1,182 | 36.0% | -9.0% | -0.0000 |
| 2023 | 1,085 | 34.5% | -19.6% | -0.0000 |
| 2024 | 1,140 | 33.2% | -18.1% | -0.0000 |
| 2025 | 1,062 | 34.6% | -14.0% | -0.0000 |
| 2026 | 1,050 | 37.5% | -8.0% | -0.0000 |

Coeficientes del modelo (último año entrenado): `{'d_elo': 0.604, 'd_selo': 0.453, 'd_elo_bo5': 0.618, 'd_log_n': -0.216, 'd_log_ns': 0.232, 'd_log_rank': 0.26}`

## WTA (prueba 2015–2026, 28,161 partidos)

### Precisión de las probabilidades

Log loss y Brier: más bajo es mejor. El mercado (Pinnacle sin margen) es la vara a vencer.

|  | n | accuracy | log_loss | brier |
|---|---|---|---|---|
| modelo (logística) | 28,161 | 64.8% | 0.6216 | 0.2166 |
| Elo puro | 28,161 | 64.5% | 0.6287 | 0.2195 |
| modelo (partidos con cuota PS) | 25,488 | 64.6% | 0.6230 | 0.2172 |
| mercado Pinnacle sin margen | 25,488 | 67.4% | 0.5952 | 0.2053 |

### Calibración del modelo (error medio de calibración: 0.81%)

| rango | n | prob_media | frecuencia_real | error |
|---|---|---|---|---|
| 0%-10% | 400 | 7.7% | 5.0% | -2.7% |
| 10%-20% | 2,675 | 16.0% | 17.0% | 1.1% |
| 20%-30% | 6,010 | 25.4% | 25.9% | 0.4% |
| 30%-40% | 8,813 | 35.2% | 35.9% | 0.7% |
| 40%-50% | 10,263 | 45.1% | 46.1% | 1.0% |
| 50%-60% | 10,263 | 54.9% | 53.9% | -1.0% |
| 60%-70% | 8,813 | 64.8% | 64.1% | -0.7% |
| 70%-80% | 6,010 | 74.6% | 74.1% | -0.4% |
| 80%-90% | 2,675 | 84.0% | 83.0% | -1.1% |
| 90%-100% | 400 | 92.3% | 95.0% | 2.7% |

### Apuestas simuladas (Kelly 1/4, tope 5% por apuesta, cuotas 1.01–10, ambos jugadores con ≥20 partidos)

`flat_roi` = ganancia por unidad apostando siempre lo mismo. `final_bankroll` = bankroll final partiendo de 1.0.

| book | min_edge | bets | hit_rate | avg_odds | flat_roi | kelly_roi | final_bankroll | max_drawdown |
|---|---|---|---|---|---|---|---|---|
| avg | 2.0% | 14,456 | 37.4% | 2.9342 | -11.0% | -14.0% | 0.0000 | 100.0% |
| avg | 5.0% | 12,151 | 35.1% | 3.0721 | -12.4% | -14.9% | 0.0000 | 100.0% |
| avg | 10.0% | 9,184 | 32.2% | 3.2935 | -13.5% | -14.6% | 0.0000 | 100.0% |
| ps | 2.0% | 15,681 | 39.5% | 2.9815 | -4.6% | -7.6% | 0.0000 | 100.0% |
| ps | 5.0% | 13,444 | 37.4% | 3.1222 | -4.8% | -8.7% | 0.0000 | 100.0% |
| ps | 10.0% | 10,442 | 34.0% | 3.3562 | -6.2% | -7.9% | 0.0000 | 100.0% |
| max | 2.0% | 19,097 | 40.1% | 3.0095 | -2.6% | -4.3% | 0.0000 | 100.0% |
| max | 5.0% | 16,639 | 38.2% | 3.1364 | -2.6% | -4.8% | 0.0000 | 100.0% |
| max | 10.0% | 13,131 | 34.8% | 3.3603 | -3.9% | -4.8% | 0.0000 | 100.0% |

### Por año (configuración base: cuota promedio, EV ≥ 5%)

| year | bets | hit_rate | flat_roi | pnl_kelly |
|---|---|---|---|---|
| 2015 | 1,066 | 36.4% | -9.7% | -0.9723 |
| 2016 | 1,034 | 35.5% | -13.0% | -0.0276 |
| 2017 | 1,081 | 36.0% | -12.1% | -0.0001 |
| 2018 | 1,087 | 38.1% | -8.7% | -0.0000 |
| 2019 | 1,099 | 36.1% | -15.0% | -0.0000 |
| 2020 | 491 | 40.7% | -5.6% | -0.0000 |
| 2021 | 1,113 | 32.7% | -18.5% | -0.0000 |
| 2022 | 989 | 35.1% | -11.9% | -0.0000 |
| 2023 | 1,037 | 33.6% | -12.0% | -0.0000 |
| 2024 | 1,106 | 35.5% | -5.9% | -0.0000 |
| 2025 | 1,023 | 34.1% | -11.6% | -0.0000 |
| 2026 | 1,025 | 30.7% | -20.8% | -0.0000 |

Coeficientes del modelo (último año entrenado): `{'d_elo': 0.932, 'd_selo': 0.386, 'd_elo_bo5': 0.0, 'd_log_n': -0.065, 'd_log_ns': 0.105, 'd_log_rank': 0.176}`
