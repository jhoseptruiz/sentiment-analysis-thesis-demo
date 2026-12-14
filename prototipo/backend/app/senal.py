# -*- coding: utf-8 -*-
"""Cálculo de la señal informativa (Ecuación 1.1) y de la métrica de impacto.

Señal = w1 · Sentimiento + (1 − w1) · Indicador, todo en [−1, 1].
- Sentimiento: promedio simple (+1 / 0 / −1) de los eventos relevantes de las últimas 3 jornadas; 0 si no hay.
- Indicador por defecto: cruce de medias continuo = tanh(brecha MA20/MA50 ÷ desv. estándar de la brecha en 250 jornadas).
Lo usan el proceso programado (CU_25) y la API.
"""
import numpy as np
import pandas as pd

VENTANA = 3
VALOR_CLASE = {"positiva": 1, "neutra": 0, "negativa": -1}


def cruce_medias(cierre: pd.Series) -> pd.Series:
    brecha = cierre.rolling(20).mean() / cierre.rolling(50).mean() - 1
    return np.tanh(brecha / brecha.rolling(250, min_periods=60).std())


def sentimiento(jornadas: pd.Index, eventos: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """eventos: columnas jornada (Timestamp) y s (+1/0/−1), un registro por evento relevante.
    Devuelve el promedio móvil de 3 jornadas y el número de eventos considerados."""
    if eventos.empty:
        cero = pd.Series(0.0, index=jornadas)
        return cero, cero
    g = eventos.groupby("jornada")["s"]
    suma = g.sum().reindex(jornadas).fillna(0).rolling(VENTANA, min_periods=1).sum()
    cuenta = g.count().reindex(jornadas).fillna(0).rolling(VENTANA, min_periods=1).sum()
    return (suma / cuenta.where(cuenta > 0)).fillna(0.0), cuenta


def senal(sent: pd.Series, tecnico: pd.Series, w1: float = 0.5) -> pd.Series:
    return (w1 * sent + (1 - w1) * tecnico).clip(-1, 1)


def impacto(retornos: pd.Series, dias_clase: set, hasta) -> str | None:
    """Métrica de impacto (alto/medio/bajo). El RF la define en general; esta es la fórmula candidata del prototipo:
    mediana del |retorno| en las jornadas con noticias de la clase ÷ mediana del |retorno| en todas las jornadas del último año.
    """
    r = retornos[retornos.index < hasta].iloc[-250:].dropna()
    if r.empty:
        return None
    mov = r[r.index.isin(dias_clase)].abs()
    base = r.abs().median()
    if len(mov) < 5 or not base:
        return None
    x = mov.median() / base
    return "alto" if x > 1.5 else ("bajo" if x < 0.75 else "medio")
