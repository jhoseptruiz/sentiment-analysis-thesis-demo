# Prueba realista de la señal v2

Periodo 2025-01-02 → 2026-11-12 · 31 emisores · 12214 emisor-días · noticias fuera de muestra: 9074

**Versión limpia:** se excluyen 57 sesiones con precios congelados en Yahoo (más de la mitad de los emisores con cierre repetido), las 5 previas y la siguiente: 2418 emisor-días fuera.

## 1. ¿El sentimiento coincide con lo que hizo el mercado? (estudio de eventos, días con noticias)

Retorno anormal medio (acción − promedio de los otros 30 emisores) en puntos base. t = diferencia pos − neg.

| Fuente | Clase | Días | AR día −1 | **AR día 0** | AR día +1 |
|---|---|---|---|---|---|
| Modelo (fuera de muestra) | neg | 323 | -8.5 | **-3.8** ± 10.4 | +16.8 |
| Modelo (fuera de muestra) | neu | 1260 | +5.6 | **+2.2** ± 4.6 | +7.5 |
| Modelo (fuera de muestra) | pos | 527 | +22.8 | **+29.1** ± 9.4 | +4.8 |
| Etiquetas Claude (oráculo) | neg | 236 | +0.3 | **-28.4** ± 13.4 | +16.0 |
| Etiquetas Claude (oráculo) | neu | 1139 | +5.4 | **+7.9** ± 5.0 | +5.5 |
| Etiquetas Claude (oráculo) | pos | 491 | +23.2 | **+32.5** ± 9.9 | +14.6 |
| Modelo, sin titulares de bolsa | neg | 286 | +1.4 | **+7.2** ± 10.0 | +16.4 |
| Modelo, sin titulares de bolsa | neu | 1249 | +1.8 | **+3.0** ± 4.8 | +9.1 |
| Modelo, sin titulares de bolsa | pos | 480 | +28.5 | **+22.7** ± 9.4 | +2.6 |

- Modelo (fuera de muestra): diferencia pos − neg el día 0 = **+32.9 pb** (t = 2.34); concordancia de signo con el retorno anormal = 52.5% (n = 850)
- Etiquetas Claude (oráculo): diferencia pos − neg el día 0 = **+61.0 pb** (t = 3.66); concordancia de signo con el retorno anormal = 53.9% (n = 727)
- Modelo, sin titulares de bolsa: diferencia pos − neg el día 0 = **+15.5 pb** (t = 1.13); concordancia de signo con el retorno anormal = 51.7% (n = 766)

## 2. Valor informativo hacia adelante (coeficiente de información diario, entre emisores)

IC = correlación de rangos entre la señal al cierre de t y el retorno anormal siguiente (5 días: sin traslape). t > 2 ≈ significativo.

| Serie | IC 1 día (t) | IC 5 días (t) | Cambios de signo/mes | % cerca de 0 |
|---|---|---|---|---|
| Sprom_modelo | -0.006 (-0.6) | -0.015 (-0.8) | 2.97 | 84% |
| Sneto_modelo | -0.005 (-0.5) | -0.018 (-0.9) | 2.97 | 84% |
| Sprob_modelo | -0.005 (-0.6) | -0.017 (-0.8) | 3.71 | 81% |
| Sprom_claude | +0.014 (+1.5) | -0.021 (-1.0) | 2.68 | 86% |
| cruce_cont | +0.024 (+2.3) | +0.073 (+2.8) | 0.46 | 7% |
| rsi_reversion | +0.015 (+1.5) | -0.006 (-0.2) | 2.40 | 29% |
| rsi_inercia | -0.015 (-1.5) | +0.006 (+0.2) | 2.40 | 29% |
| macd_norm | -0.029 (-2.8) | -0.049 (-2.1) | 1.66 | 7% |
| mom20 | -0.008 (-0.8) | +0.006 (+0.2) | 1.91 | 7% |

## 3. Fórmula: Señal = w·S + (1−w)·I  (w elegido en 2025, evaluado en 2026)

| S | I | w | IC 5d 2025 (t) | **IC 5d 2026 (t)** | IC 1d 2026 (t) | Cambios/mes |
|---|---|---|---|---|---|---|
| Sprom_modelo | cruce_cont | 0 ← | +0.095 (+3.1) | **+0.053 (+1.1)** | +0.011 (+0.6) | 0.46 |
| Sprom_modelo | cruce_cont | 0.25 | +0.086 (+2.7) | **+0.065 (+1.3)** | +0.006 (+0.3) | 0.58 |
| Sprom_modelo | cruce_cont | 0.5 | +0.082 (+2.7) | **+0.073 (+1.5)** | +0.003 (+0.2) | 1.07 |
| Sprom_modelo | cruce_cont | 0.75 | +0.078 (+2.5) | **+0.078 (+1.8)** | +0.004 (+0.2) | 1.27 |
| Sprom_modelo | cruce_cont | 1 | -0.004 (-0.2) | **+0.021 (+0.5)** | -0.022 (-1.4) | 2.97 |
| Sprom_modelo | rsi_reversion | 0 | -0.067 (-2.2) | **+0.076 (+1.6)** | +0.063 (+3.8) | 2.40 |
| Sprom_modelo | rsi_reversion | 0.25 | -0.065 (-2.3) | **+0.068 (+1.5)** | +0.041 (+2.5) | 2.81 |
| Sprom_modelo | rsi_reversion | 0.5 | -0.061 (-2.3) | **+0.059 (+1.4)** | +0.024 (+1.5) | 3.06 |
| Sprom_modelo | rsi_reversion | 0.75 | -0.057 (-2.1) | **+0.065 (+1.5)** | +0.024 (+1.5) | 3.10 |
| Sprom_modelo | rsi_reversion | 1 ← | -0.004 (-0.2) | **+0.021 (+0.5)** | -0.022 (-1.4) | 2.97 |
| Sprom_modelo | mom20 | 0 | +0.060 (+2.2) | **-0.052 (-1.1)** | -0.049 (-3.0) | 1.91 |
| Sprom_modelo | mom20 | 0.25 | +0.060 (+2.2) | **-0.049 (-1.0)** | -0.051 (-3.2) | 1.94 |
| Sprom_modelo | mom20 | 0.5 ← | +0.064 (+2.4) | **-0.031 (-0.7)** | -0.047 (-3.0) | 2.29 |
| Sprom_modelo | mom20 | 0.75 | +0.053 (+2.0) | **-0.001 (-0.0)** | -0.036 (-2.4) | 2.45 |
| Sprom_modelo | mom20 | 1 | -0.004 (-0.2) | **+0.021 (+0.5)** | -0.022 (-1.4) | 2.97 |
| Sprob_modelo | cruce_cont | 0 ← | +0.095 (+3.1) | **+0.053 (+1.1)** | +0.011 (+0.6) | 0.46 |
| Sprob_modelo | cruce_cont | 0.25 | +0.087 (+2.7) | **+0.060 (+1.2)** | +0.006 (+0.3) | 0.57 |
| Sprob_modelo | cruce_cont | 0.5 | +0.082 (+2.6) | **+0.072 (+1.5)** | +0.001 (+0.1) | 0.88 |
| Sprob_modelo | cruce_cont | 0.75 | +0.078 (+2.6) | **+0.078 (+1.7)** | +0.001 (+0.1) | 1.36 |
| Sprob_modelo | cruce_cont | 1 | +0.004 (+0.1) | **+0.037 (+0.9)** | -0.021 (-1.4) | 3.71 |
| Sprob_modelo | rsi_reversion | 0 | -0.067 (-2.2) | **+0.076 (+1.6)** | +0.063 (+3.8) | 2.40 |
| Sprob_modelo | rsi_reversion | 0.25 | -0.069 (-2.4) | **+0.074 (+1.6)** | +0.046 (+2.8) | 2.73 |
| Sprob_modelo | rsi_reversion | 0.5 | -0.062 (-2.2) | **+0.067 (+1.6)** | +0.028 (+1.7) | 3.03 |
| Sprob_modelo | rsi_reversion | 0.75 | -0.049 (-1.7) | **+0.063 (+1.5)** | +0.020 (+1.2) | 3.12 |
| Sprob_modelo | rsi_reversion | 1 ← | +0.004 (+0.1) | **+0.037 (+0.9)** | -0.021 (-1.4) | 3.71 |
| Sprob_modelo | mom20 | 0 | +0.060 (+2.2) | **-0.052 (-1.1)** | -0.049 (-3.0) | 1.91 |
| Sprob_modelo | mom20 | 0.25 | +0.059 (+2.2) | **-0.052 (-1.1)** | -0.051 (-3.2) | 1.92 |
| Sprob_modelo | mom20 | 0.5 ← | +0.061 (+2.3) | **-0.031 (-0.7)** | -0.048 (-3.1) | 2.16 |
| Sprob_modelo | mom20 | 0.75 | +0.052 (+1.9) | **-0.005 (-0.1)** | -0.040 (-2.7) | 2.48 |
| Sprob_modelo | mom20 | 1 | +0.004 (+0.1) | **+0.037 (+0.9)** | -0.021 (-1.4) | 3.71 |
| Sneto_modelo | cruce_cont | 0 ← | +0.095 (+3.1) | **+0.053 (+1.1)** | +0.011 (+0.6) | 0.46 |
| Sneto_modelo | cruce_cont | 0.25 | +0.086 (+2.7) | **+0.058 (+1.2)** | +0.006 (+0.3) | 0.54 |
| Sneto_modelo | cruce_cont | 0.5 | +0.087 (+2.7) | **+0.061 (+1.3)** | -0.002 (-0.1) | 0.80 |
| Sneto_modelo | cruce_cont | 0.75 | +0.077 (+2.4) | **+0.069 (+1.6)** | +0.000 (+0.0) | 1.29 |
| Sneto_modelo | cruce_cont | 1 | -0.004 (-0.1) | **+0.018 (+0.4)** | -0.022 (-1.4) | 2.97 |
| Sneto_modelo | rsi_reversion | 0 | -0.067 (-2.2) | **+0.076 (+1.6)** | +0.063 (+3.8) | 2.40 |
| Sneto_modelo | rsi_reversion | 0.25 | -0.070 (-2.5) | **+0.069 (+1.6)** | +0.046 (+2.8) | 2.66 |
| Sneto_modelo | rsi_reversion | 0.5 | -0.059 (-2.1) | **+0.061 (+1.5)** | +0.026 (+1.6) | 3.03 |
| Sneto_modelo | rsi_reversion | 0.75 | -0.054 (-2.0) | **+0.065 (+1.6)** | +0.024 (+1.4) | 3.11 |
| Sneto_modelo | rsi_reversion | 1 ← | -0.004 (-0.1) | **+0.018 (+0.4)** | -0.022 (-1.4) | 2.97 |
| Sneto_modelo | mom20 | 0 ← | +0.060 (+2.2) | **-0.052 (-1.1)** | -0.049 (-3.0) | 1.91 |
| Sneto_modelo | mom20 | 0.25 | +0.059 (+2.2) | **-0.059 (-1.2)** | -0.052 (-3.3) | 1.91 |
| Sneto_modelo | mom20 | 0.5 | +0.057 (+2.1) | **-0.042 (-0.9)** | -0.050 (-3.1) | 2.03 |
| Sneto_modelo | mom20 | 0.75 | +0.049 (+1.8) | **-0.013 (-0.3)** | -0.043 (-2.8) | 2.44 |
| Sneto_modelo | mom20 | 1 | -0.004 (-0.1) | **+0.018 (+0.4)** | -0.022 (-1.4) | 2.97 |

← = peso elegido con 2025.
