"""Prueba E: entrenar con etiquetas sacadas del precio y evaluar contra la muestra humana.

Etiqueta de mercado: retorno anormal (acción − promedio de las 10) sumado en una ventana;
si |z| > umbral → +1/−1, si no → 0. Se entrena con titulares anteriores al corte de prueba.
"""
import sys
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import cohen_kappa_score, f1_score
from sklearn.pipeline import FeatureUnion, Pipeline

sys.path.insert(0, ".")
from entrenar import CORTE_TEST, EMPRESAS, texto

PANEL = "/home/jhosept/pruebas_senal/resultados_2026-11-21_0234/panel.csv"
P = pd.read_csv(PANEL, encoding="utf-8-sig", parse_dates=["sesion"])[["sesion", "ticker", "ret0"]].dropna()
P["abn"] = P.ret0 - P.groupby("sesion").ret0.transform("mean")
P = P.sort_values(["ticker", "sesion"])
g = P.groupby("ticker").abn
P["w_t0"] = P.abn
P["w_t0t1"] = P.abn + g.shift(-1)
P["w_tm1t1"] = g.shift(1) + P.abn + g.shift(-1)

C = pd.read_csv("../etiquetado/etiquetas_claude.csv", parse_dates=["sesion"])
H = pd.read_csv("../etiquetado/muestra_humana_anotador1.csv", sep=";", encoding="utf-8-sig")
H.columns = ["id", "emp", "tit", "r", "s"]
H["h"] = np.where(H.r == 1, H.s, 0)
D = C.merge(P, on=["ticker", "sesion"], how="left")
D["x"] = [texto(EMPRESAS[t], s) for t, s in zip(D.ticker, D.titulo)]
D["claude"] = np.where(D.relevante == 1, D.sentimiento, 0)

test = D[D.id.isin(H.id)].merge(H[["id", "h"]], on="id")
titulos_test = set(D[D.sesion >= CORTE_TEST].titulo)
train = D[(D.sesion < CORTE_TEST) & ~D.titulo.isin(titulos_test)]


def modelo():
    return Pipeline([
        ("vec", FeatureUnion([
            ("pal", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("car", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True)),
        ])),
        ("lr", LogisticRegression(C=2, max_iter=3000, class_weight="balanced")),
    ])


def medir(nombre, y_train, tr):
    m = modelo().fit(tr.x, y_train)
    p = m.predict(test.x)
    print(f"| {nombre} | {len(tr)} | {f1_score(test.h, p, average='macro'):.3f} | "
          f"{cohen_kappa_score(test.h, p):.3f} | {np.mean(p == test.h):.0%} |")


print("Evaluación contra la muestra humana (aporte a la señal: +1 / 0 / −1), 200 titulares\n")
print("| Etiquetas de entrenamiento | Titulares | Macro-F1 | Kappa | Exactitud |")
print("|---|---|---|---|---|")
medir("Claude (referencia)", train.claude, train)
for ventana in ["w_t0", "w_t0t1", "w_tm1t1"]:
    tr = train[train[ventana].notna()]
    z = tr[ventana] / tr.groupby("ticker")[ventana].transform("std")
    for u in [0.5, 1.0]:
        y = np.where(z.abs() > u, np.sign(z), 0).astype(int)
        medir(f"Mercado {ventana}, |z|>{u}", y, tr)
# Base tonta: todo neutro
print(f"| Todo neutro (piso) | — | {f1_score(test.h, np.zeros(len(test)), average='macro'):.3f} | 0.000 | {np.mean(test.h == 0):.0%} |")
