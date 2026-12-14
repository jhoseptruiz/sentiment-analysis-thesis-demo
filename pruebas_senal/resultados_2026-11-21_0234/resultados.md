# Resultados de las pruebas de la señal

Ejecutado: 2026-11-21 02:40. Activos con precios: 10. Sesiones totales: 7470. Ventana de sentimiento: 3 días hábiles. Cierre usado para asignar noticias: 16:00 (America/Santiago).

Noticias: 2797 titulares descargados, 2351 vinculados por alias (84%), 2181 eventos tras agrupar duplicados. Desde 2025-11-26.

Clases de sentimiento (BETO): positivas 565, neutras 1496, negativas 290. Confianza media 0.91.

Eventos por activo: BSANTANDER.SN 116, CCU.SN 196, CENCOSUD.SN 277, CHILE.SN 149, CMPC.SN 186, COPEC.SN 302, ENELCHILE.SN 49, FALABELLA.SN 304, LTM.SN 328, SQM-B.SN 274.

Cobertura: en el 78% de las sesiones-activo hay al menos un evento en la ventana; en el 22% restante el sentimiento queda en 0 y la señal depende solo del indicador.


## 1. Indicadores técnicos normalizados a [-1, 1]

Acierto = proporción de sesiones en que el signo del indicador coincide con el signo del retorno posterior. 'Distinto de 50%' marca si el acierto se aleja de 50% más de dos errores estándar (los retornos a 5 días se traslapan, así que esa marca es optimista). La fila de referencia es el acierto de decir siempre 'al alza'.

| serie | acierto_1d | spearman_1d | acierto_5d | spearman_5d | saturado_% | cerca_de_0_% | cambios_signo_mes | n_1d |
|---|---|---|---|---|---|---|---|---|
| cruce_bin | 0.512 | 0.019 | 0.517 | 0.020 | 100.000 | 0.000 | 0.445 | 6311 |
| cruce_cont | 0.513 | 0.021 | 0.521 | 0.031 | 24.789 | 8.638 | 0.450 | 5733 |
| rsi_inercia | 0.495 | -0.009 | 0.499 | -0.008 | 0.286 | 32.469 | 2.424 | 6649 |
| rsi_reversion | 0.505 | 0.009 | 0.501 | 0.008 | 0.286 | 32.469 | 2.424 | 6649 |
| macd_norm | 0.490 | -0.018 | 0.502 | -0.012 | 18.706 | 9.491 | 1.685 | 6213 |
| volumen_anomalo | 0.505 | 0.016 | 0.489 | -0.017 | 0.888 | 55.822 | 10.172 | 3755 |
| siempre al alza (referencia) | 0.506 | - | 0.541 | - | - | - | - | 6788 |


Distinto de 50% (1d / 5d): cruce_bin no/sí; cruce_cont no/sí; rsi_inercia no/no; rsi_reversion no/no; macd_norm no/no; volumen_anomalo no/no


Correlación entre indicadores (Pearson):

| | cruce_bin | cruce_cont | rsi_inercia | rsi_reversion | macd_norm | volumen_anomalo |
|---|---|---|---|---|---|---|
| cruce_bin | 1.00 | 0.88 | 0.49 | -0.49 | -0.13 | 0.04 |
| cruce_cont | 0.88 | 1.00 | 0.57 | -0.57 | -0.15 | 0.03 |
| rsi_inercia | 0.49 | 0.57 | 1.00 | -1.00 | 0.58 | 0.24 |
| rsi_reversion | -0.49 | -0.57 | -1.00 | 1.00 | -0.58 | -0.24 |
| macd_norm | -0.13 | -0.15 | 0.58 | -0.58 | 1.00 | 0.11 |
| volumen_anomalo | 0.04 | 0.03 | 0.24 | -0.24 | 0.11 | 1.00 |


## 2. Agregación del sentimiento

Concordancia del mismo día (sentimiento de las noticias de una sesión vs. signo del retorno de esa sesión): 0.520 en 408 sesiones (distinto de 50%: no). Mide si el clasificador capta la dirección de la noticia, no si predice.

| serie | acierto_1d | spearman_1d | acierto_5d | spearman_5d | saturado_% | cerca_de_0_% | cambios_signo_mes | n_1d |
|---|---|---|---|---|---|---|---|---|
| S_prom | 0.505 | 0.019 | 0.516 | 0.015 | 12.276 | 55.447 | 3.359 | 854 |
| S_pond | 0.507 | 0.023 | 0.515 | 0.016 | 12.276 | 55.285 | 3.300 | 934 |


S_prom vs S_pond: correlación 0.998; distinto signo en 6.3% de las sesiones con noticias.


## 3. Señal combinada (sentimiento ponderado por confianza + indicador)

Solo en el período con noticias. Sirve para ver cuánto cambia el comportamiento con los pesos, no para elegir los pesos que mejor 'aciertan' (eso sería sobreajustar a esta muestra).

| indicador | w1 | w2 | acierto_1d | acierto_5d | spearman_5d | cambios_signo_mes | n_1d |
|---|---|---|---|---|---|---|---|
| cruce_bin | 0.500 | 0.500 | 0.502 | 0.491 | 0.001 | 0.488 | 1796 |
| cruce_bin | 0.300 | 0.700 | 0.503 | 0.494 | 0.001 | 0.461 | 1919 |
| cruce_bin | 0.700 | 0.300 | 0.495 | 0.498 | -0.002 | 2.382 | 1919 |
| cruce_cont | 0.500 | 0.500 | 0.499 | 0.494 | -0.010 | 2.134 | 1919 |
| cruce_cont | 0.300 | 0.700 | 0.503 | 0.495 | -0.007 | 0.922 | 1919 |
| cruce_cont | 0.700 | 0.300 | 0.494 | 0.493 | -0.011 | 2.732 | 1919 |
| rsi_inercia | 0.500 | 0.500 | 0.497 | 0.501 | -0.014 | 3.380 | 1919 |
| rsi_inercia | 0.300 | 0.700 | 0.500 | 0.490 | -0.031 | 3.090 | 1919 |
| rsi_inercia | 0.700 | 0.300 | 0.499 | 0.503 | -0.008 | 3.440 | 1919 |
| rsi_reversion | 0.500 | 0.500 | 0.513 | 0.499 | 0.033 | 3.841 | 1919 |
| rsi_reversion | 0.300 | 0.700 | 0.516 | 0.507 | 0.039 | 3.628 | 1919 |
| rsi_reversion | 0.700 | 0.300 | 0.510 | 0.509 | 0.031 | 3.841 | 1919 |
| macd_norm | 0.500 | 0.500 | 0.486 | 0.488 | -0.046 | 2.655 | 1919 |
| macd_norm | 0.300 | 0.700 | 0.486 | 0.477 | -0.062 | 2.074 | 1919 |
| macd_norm | 0.700 | 0.300 | 0.492 | 0.500 | -0.023 | 3.150 | 1919 |
| volumen_anomalo | 0.500 | 0.500 | 0.507 | 0.503 | 0.007 | 6.696 | 1450 |
| volumen_anomalo | 0.300 | 0.700 | 0.503 | 0.498 | -0.002 | 7.419 | 1450 |
| volumen_anomalo | 0.700 | 0.300 | 0.510 | 0.503 | 0.008 | 6.090 | 1450 |

