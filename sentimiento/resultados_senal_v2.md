# Prueba realista de la señal v2

Periodo 2025-01-02 → 2026-11-20 · 31 emisores · 14632 emisor-días · noticias fuera de muestra: 9074

## 1. ¿El sentimiento coincide con lo que hizo el mercado? (estudio de eventos, días con noticias)

Retorno anormal medio (acción − promedio de los otros 30 emisores) en puntos base. t = diferencia pos − neg.

| Fuente | Clase | Días | AR día −1 | **AR día 0** | AR día +1 |
|---|---|---|---|---|---|
| Modelo (fuera de muestra) | neg | 382 | -8.8 | **-2.0** ± 9.1 | +15.1 |
| Modelo (fuera de muestra) | neu | 1629 | +3.1 | **-0.3** ± 3.9 | +4.7 |
| Modelo (fuera de muestra) | pos | 682 | +19.3 | **+25.2** ± 8.3 | +4.2 |
| Etiquetas Claude (oráculo) | neg | 291 | -3.2 | **-25.5** ± 11.1 | +11.1 |
| Etiquetas Claude (oráculo) | neu | 1466 | +2.4 | **+4.1** ± 4.2 | +0.9 |
| Etiquetas Claude (oráculo) | pos | 623 | +22.4 | **+29.6** ± 8.9 | +18.1 |
| Modelo, sin titulares de bolsa | neg | 337 | +0.5 | **+8.0** ± 8.7 | +15.3 |
| Modelo, sin titulares de bolsa | neu | 1616 | -0.3 | **+0.7** ± 4.0 | +5.7 |
| Modelo, sin titulares de bolsa | pos | 617 | +25.4 | **+20.1** ± 8.5 | +3.9 |

- Modelo (fuera de muestra): diferencia pos − neg el día 0 = **+27.1 pb** (t = 2.21); concordancia de signo con el retorno anormal = 51.8% (n = 1044)
- Etiquetas Claude (oráculo): diferencia pos − neg el día 0 = **+55.0 pb** (t = 3.86); concordancia de signo con el retorno anormal = 54.1% (n = 898)
- Modelo, sin titulares de bolsa: diferencia pos − neg el día 0 = **+12.1 pb** (t = 0.99); concordancia de signo con el retorno anormal = 51.1% (n = 937)

## 2. Valor informativo hacia adelante (coeficiente de información diario, entre emisores)

IC = correlación de rangos entre la señal al cierre de t y el retorno anormal siguiente (5 días: sin traslape). t > 2 ≈ significativo.

| Serie | IC 1 día (t) | IC 5 días (t) | Cambios de signo/mes | % cerca de 0 |
|---|---|---|---|---|
| Sprom_modelo | -0.006 (-0.6) | -0.006 (-0.3) | 2.93 | 83% |
| Sneto_modelo | -0.004 (-0.5) | -0.009 (-0.5) | 2.93 | 83% |
| Sprob_modelo | -0.003 (-0.4) | -0.004 (-0.2) | 3.74 | 81% |
| Sprom_claude | +0.012 (+1.3) | -0.001 (-0.0) | 2.78 | 86% |
| cruce_cont | +0.028 (+2.7) | +0.081 (+3.4) | 0.44 | 8% |
| rsi_reversion | +0.013 (+1.4) | -0.021 (-0.9) | 2.11 | 29% |
| rsi_inercia | -0.013 (-1.4) | +0.021 (+0.9) | 2.11 | 29% |
| macd_norm | -0.034 (-3.4) | -0.038 (-1.8) | 1.56 | 10% |
| mom20 | -0.009 (-0.9) | +0.027 (+1.2) | 1.90 | 12% |

## 3. Fórmula: Señal = w·S + (1−w)·I  (w elegido en 2025, evaluado en 2026)

| S | I | w | IC 5d 2025 (t) | **IC 5d 2026 (t)** | IC 1d 2026 (t) | Cambios/mes |
|---|---|---|---|---|---|---|
| Sprom_modelo | cruce_cont | 0 ← | +0.095 (+3.1) | **+0.070 (+1.7)** | +0.024 (+1.4) | 0.44 |
| Sprom_modelo | cruce_cont | 0.25 | +0.086 (+2.7) | **+0.076 (+1.9)** | +0.019 (+1.1) | 0.60 |
| Sprom_modelo | cruce_cont | 0.5 | +0.082 (+2.7) | **+0.080 (+2.1)** | +0.015 (+0.9) | 1.08 |
| Sprom_modelo | cruce_cont | 0.75 | +0.078 (+2.5) | **+0.081 (+2.3)** | +0.015 (+1.0) | 1.28 |
| Sprom_modelo | cruce_cont | 1 | -0.004 (-0.2) | **+0.003 (+0.1)** | -0.016 (-1.3) | 2.93 |
| Sprom_modelo | rsi_reversion | 0 | -0.067 (-2.2) | **+0.034 (+0.9)** | +0.043 (+3.1) | 2.11 |
| Sprom_modelo | rsi_reversion | 0.25 | -0.065 (-2.3) | **+0.023 (+0.6)** | +0.026 (+1.9) | 2.58 |
| Sprom_modelo | rsi_reversion | 0.5 | -0.061 (-2.3) | **+0.010 (+0.3)** | +0.014 (+1.0) | 2.86 |
| Sprom_modelo | rsi_reversion | 0.75 | -0.057 (-2.1) | **+0.014 (+0.4)** | +0.014 (+1.0) | 2.89 |
| Sprom_modelo | rsi_reversion | 1 ← | -0.004 (-0.2) | **+0.003 (+0.1)** | -0.016 (-1.3) | 2.93 |
| Sprom_modelo | mom20 | 0 | +0.060 (+2.2) | **-0.028 (-0.7)** | -0.039 (-2.2) | 1.90 |
| Sprom_modelo | mom20 | 0.25 | +0.060 (+2.2) | **-0.029 (-0.7)** | -0.040 (-2.7) | 1.95 |
| Sprom_modelo | mom20 | 0.5 ← | +0.064 (+2.4) | **-0.016 (-0.4)** | -0.037 (-2.6) | 2.31 |
| Sprom_modelo | mom20 | 0.75 | +0.053 (+2.0) | **+0.003 (+0.1)** | -0.030 (-2.2) | 2.46 |
| Sprom_modelo | mom20 | 1 | -0.004 (-0.2) | **+0.003 (+0.1)** | -0.016 (-1.3) | 2.93 |
| Sprob_modelo | cruce_cont | 0 ← | +0.095 (+3.1) | **+0.070 (+1.7)** | +0.024 (+1.4) | 0.44 |
| Sprob_modelo | cruce_cont | 0.25 | +0.087 (+2.7) | **+0.072 (+1.7)** | +0.019 (+1.2) | 0.58 |
| Sprob_modelo | cruce_cont | 0.5 | +0.082 (+2.6) | **+0.076 (+1.9)** | +0.014 (+0.9) | 0.92 |
| Sprob_modelo | cruce_cont | 0.75 | +0.078 (+2.6) | **+0.075 (+2.1)** | +0.013 (+0.9) | 1.38 |
| Sprob_modelo | cruce_cont | 1 | +0.004 (+0.1) | **+0.026 (+0.9)** | -0.012 (-0.9) | 3.74 |
| Sprob_modelo | rsi_reversion | 0 | -0.067 (-2.2) | **+0.034 (+0.9)** | +0.043 (+3.1) | 2.11 |
| Sprob_modelo | rsi_reversion | 0.25 | -0.069 (-2.4) | **+0.028 (+0.7)** | +0.029 (+2.1) | 2.51 |
| Sprob_modelo | rsi_reversion | 0.5 | -0.062 (-2.2) | **+0.018 (+0.5)** | +0.017 (+1.2) | 2.84 |
| Sprob_modelo | rsi_reversion | 0.75 | -0.049 (-1.7) | **+0.018 (+0.5)** | +0.009 (+0.7) | 2.96 |
| Sprob_modelo | rsi_reversion | 1 ← | +0.004 (+0.1) | **+0.026 (+0.9)** | -0.012 (-0.9) | 3.74 |
| Sprob_modelo | mom20 | 0 | +0.060 (+2.2) | **-0.028 (-0.7)** | -0.039 (-2.2) | 1.90 |
| Sprob_modelo | mom20 | 0.25 | +0.059 (+2.2) | **-0.030 (-0.8)** | -0.039 (-2.7) | 1.98 |
| Sprob_modelo | mom20 | 0.5 ← | +0.061 (+2.3) | **-0.017 (-0.5)** | -0.037 (-2.7) | 2.23 |
| Sprob_modelo | mom20 | 0.75 | +0.052 (+1.9) | **+0.001 (+0.0)** | -0.031 (-2.4) | 2.54 |
| Sprob_modelo | mom20 | 1 | +0.004 (+0.1) | **+0.026 (+0.9)** | -0.012 (-0.9) | 3.74 |
| Sneto_modelo | cruce_cont | 0 ← | +0.095 (+3.1) | **+0.070 (+1.7)** | +0.024 (+1.4) | 0.44 |
| Sneto_modelo | cruce_cont | 0.25 | +0.086 (+2.7) | **+0.071 (+1.7)** | +0.018 (+1.1) | 0.56 |
| Sneto_modelo | cruce_cont | 0.5 | +0.087 (+2.7) | **+0.067 (+1.7)** | +0.012 (+0.7) | 0.86 |
| Sneto_modelo | cruce_cont | 0.75 | +0.077 (+2.4) | **+0.071 (+2.0)** | +0.011 (+0.8) | 1.30 |
| Sneto_modelo | cruce_cont | 1 | -0.004 (-0.1) | **+0.002 (+0.1)** | -0.016 (-1.2) | 2.93 |
| Sneto_modelo | rsi_reversion | 0 | -0.067 (-2.2) | **+0.034 (+0.9)** | +0.043 (+3.1) | 2.11 |
| Sneto_modelo | rsi_reversion | 0.25 | -0.070 (-2.5) | **+0.021 (+0.6)** | +0.030 (+2.2) | 2.44 |
| Sneto_modelo | rsi_reversion | 0.5 | -0.059 (-2.1) | **+0.013 (+0.4)** | +0.015 (+1.1) | 2.83 |
| Sneto_modelo | rsi_reversion | 0.75 | -0.054 (-2.0) | **+0.018 (+0.5)** | +0.014 (+1.0) | 2.89 |
| Sneto_modelo | rsi_reversion | 1 ← | -0.004 (-0.1) | **+0.002 (+0.1)** | -0.016 (-1.2) | 2.93 |
| Sneto_modelo | mom20 | 0 ← | +0.060 (+2.2) | **-0.028 (-0.7)** | -0.039 (-2.2) | 1.90 |
| Sneto_modelo | mom20 | 0.25 | +0.059 (+2.2) | **-0.039 (-1.0)** | -0.040 (-2.7) | 1.92 |
| Sneto_modelo | mom20 | 0.5 | +0.057 (+2.1) | **-0.028 (-0.8)** | -0.038 (-2.6) | 2.09 |
| Sneto_modelo | mom20 | 0.75 | +0.049 (+1.8) | **-0.007 (-0.2)** | -0.034 (-2.5) | 2.45 |
| Sneto_modelo | mom20 | 1 | -0.004 (-0.1) | **+0.002 (+0.1)** | -0.016 (-1.2) | 2.93 |

← = peso elegido con 2025.
