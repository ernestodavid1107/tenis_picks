# Resultados del backtest (fuente: sackmann)

Generado con `tenis-picks backtest`. Ver README para la metodología.

## ATP (prueba 2015–2026, 31,864 partidos)

### Precisión de las probabilidades

Log loss y Brier: más bajo es mejor. El mercado (Pinnacle sin margen) es la vara a vencer.

|  | n | accuracy | log_loss | brier |
|---|---|---|---|---|
| modelo (logística) | 31,864 | 66.2% | 0.6070 | 0.2104 |
| Elo puro | 31,864 | 65.6% | 0.6201 | 0.2152 |

### Calibración del modelo (error medio de calibración: 1.99%)

| rango | n | prob_media | frecuencia_real | error |
|---|---|---|---|---|
| 0%-10% | 1,702 | 6.3% | 7.7% | 1.4% |
| 10%-20% | 4,347 | 15.6% | 18.5% | 2.9% |
| 20%-30% | 6,991 | 25.2% | 27.1% | 1.9% |
| 30%-40% | 8,852 | 35.1% | 37.5% | 2.3% |
| 40%-50% | 9,962 | 45.1% | 46.5% | 1.5% |
| 50%-60% | 9,982 | 54.9% | 53.5% | -1.5% |
| 60%-70% | 8,852 | 64.9% | 62.5% | -2.3% |
| 70%-80% | 6,991 | 74.8% | 72.9% | -1.9% |
| 80%-90% | 4,347 | 84.4% | 81.5% | -2.9% |
| 90%-100% | 1,702 | 93.7% | 92.3% | -1.4% |

_Sin cuotas en esta fuente: no se simulan apuestas._

## WTA (prueba 2015–2026, 29,784 partidos)

### Precisión de las probabilidades

Log loss y Brier: más bajo es mejor. El mercado (Pinnacle sin margen) es la vara a vencer.

|  | n | accuracy | log_loss | brier |
|---|---|---|---|---|
| modelo (logística) | 29,784 | 65.5% | 0.6188 | 0.2153 |
| Elo puro | 29,784 | 64.8% | 0.6268 | 0.2185 |

### Calibración del modelo (error medio de calibración: 1.58%)

| rango | n | prob_media | frecuencia_real | error |
|---|---|---|---|---|
| 0%-10% | 925 | 7.2% | 7.1% | -0.1% |
| 10%-20% | 3,763 | 15.7% | 19.1% | 3.4% |
| 20%-30% | 6,531 | 25.3% | 27.7% | 2.4% |
| 30%-40% | 8,661 | 35.2% | 37.1% | 1.9% |
| 40%-50% | 9,893 | 45.1% | 45.3% | 0.2% |
| 50%-60% | 9,915 | 54.9% | 54.7% | -0.2% |
| 60%-70% | 8,661 | 64.8% | 62.9% | -1.9% |
| 70%-80% | 6,531 | 74.7% | 72.3% | -2.4% |
| 80%-90% | 3,763 | 84.3% | 80.9% | -3.4% |
| 90%-100% | 925 | 92.8% | 92.9% | 0.1% |

_Sin cuotas en esta fuente: no se simulan apuestas._
