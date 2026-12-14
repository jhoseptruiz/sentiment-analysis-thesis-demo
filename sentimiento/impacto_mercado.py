"""Prueba: ¿el titular permite estimar CUÁNTO se mueve la acción (sin importar la dirección)?

Objetivo: |z| del retorno anormal del día de la noticia (acción − promedio de las 10,
normalizado por la volatilidad de cada acción). Entrenamiento < corte de prueba; evaluación
en el período de prueba (contra el precio) y contra la muestra humana (relevancia).
"""
import re
import sys
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score

sys.path.insert(0, ".")
from entrenar import CORTE_TEST

P = pd.read_csv("/home/jhosept/pruebas_senal/resultados_2026-11-21_0234/panel.csv",
                encoding="utf-8-sig", parse_dates=["sesion"])[["sesion", "ticker", "ret0"]].dropna()
P["abn"] = P.ret0 - P.groupby("sesion").ret0.transform("mean")
P["z"] = (P.abn / P.groupby("ticker").abn.transform("std")).abs()

C = pd.read_csv("../etiquetado/etiquetas_claude.csv", parse_dates=["sesion"]).merge(P, on=["ticker", "sesion"])
H = pd.read_csv("../etiquetado/muestra_humana_anotador1.csv", sep=";", encoding="utf-8-sig")
H.columns = ["id", "emp", "tit", "r", "s"]

# Palabras que DESCRIBEN el movimiento del precio: con ellas el modelo "hace trampa",
# porque el titular se escribió después del movimiento.
DESCRIBE = r"desplom|se dispar|bolsa|acci[oó]n(?:es)? (?:sube|cae|cay[oó]|subi[oó])|ipsa|alza en|fuerte ca[ií]da|se hunde"
C["desc"] = C.titulo.str.contains(DESCRIBE, case=False, regex=True)

titulos_test = set(C[C.sesion >= CORTE_TEST].titulo)
train = C[(C.sesion < CORTE_TEST) & ~C.titulo.isin(titulos_test)]
test = C[C.sesion >= CORTE_TEST]
print(f"Entrenamiento {len(train)} · prueba {len(test)} · titulares que describen el precio: {C["desc"].sum()}\n")


def ajustar(tr):
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=3, sublinear_tf=True, strip_accents="unicode")
    X = vec.fit_transform(tr.titulo)
    base = tr.groupby("ticker").z.mean()
    m = Ridge(alpha=3.0).fit(X, tr.z - tr.ticker.map(base))  # aprende lo que el titular agrega sobre la acción
    return vec, m, base


def predecir(vec, m, base, df):
    return m.predict(vec.transform(df.titulo)) + df.ticker.map(base).fillna(base.mean()).values


for nombre, tr, te in [("con todos los titulares", train, test),
                       ("sin los que describen el precio", train[~train["desc"]], test[~test["desc"]])]:
    vec, m, base = ajustar(tr)
    p = predecir(vec, m, base, te)
    p0 = te.ticker.map(base).values
    print(f"## {nombre}")
    print(f"  Spearman con |z| real en prueba: titular {spearmanr(p, te.z)[0]:.3f} · solo la empresa {spearmanr(p0, te.z)[0]:.3f}")
    q = pd.qcut(p, 4, labels=False)
    print("  |z| real medio por cuartil de impacto estimado:", [round(te.z[q == k].mean(), 2) for k in range(4)])
    hs = te.merge(H[["id", "r", "s"]], on="id")
    hs_rel = (hs.r == 1).astype(int)
    hs_mov = ((hs.r == 1) & (hs.s != 0)).astype(int)
    ph = predecir(vec, m, base, hs)
    print(f"  Muestra humana ({len(hs)}): AUC para 'relevante' {roc_auc_score(hs_rel, ph):.3f} · "
          f"para 'relevante con +/−' {roc_auc_score(hs_mov, ph):.3f}\n")

vec, m, base = ajustar(train[~train["desc"]])
coef = pd.Series(m.coef_, index=vec.get_feature_names_out()).sort_values()
print("Palabras que más SUBEN el impacto estimado:", ", ".join(coef.index[-25:][::-1]))
print("Palabras que más lo BAJAN:", ", ".join(coef.index[:20]))
