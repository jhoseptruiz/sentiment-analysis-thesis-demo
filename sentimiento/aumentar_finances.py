"""Prueba M: sumar FinancES (titulares financieros españoles, sentimiento hacia la entidad) al entrenamiento.
FinancES no trae 'no relevante': sus ejemplos entran como relevantes con su sentimiento hacia el target."""
import sys
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, f1_score

sys.path.insert(0, ".")
from entrenar import cargar, entrenar_tfidf

MAPA = {"negative": 1, "neutral": 2, "positive": 3, "postive": 3, "neutrak": 2}


def finances():
    d = pd.concat([pd.read_parquet(f"../datos_externos/finances/FinancES_{s}_labeled_hybrid.parquet") for s in ["train", "test"]])
    d = d[d.target_sentiment.isin(MAPA)]
    return [{"x": f"{t}: {x}", "y": MAPA[s]} for t, x, s in zip(d.target, d.text, d.target_sentiment)]


def muestra():
    H = pd.read_csv("../etiquetado/muestra_humana_anotador1.csv", sep=";", encoding="utf-8-sig")
    H.columns = ["id", "emp", "titulo", "r", "s"]
    return H


if __name__ == "__main__":
    train, val, test = cargar()
    H = muestra()
    por_id = {int(f["id"]): f for f in train + val + test}
    xh = [por_id[i]["x"] for i in H.id]
    yh = np.where(H.r == 1, H.s, 0)
    sig = {0: 0, 1: -1, 2: 0, 3: 1}
    fin = finances()
    print(f"FinancES: {len(fin)} titulares")
    for nombre, tr in [("TF-IDF solo nuestros datos", train), ("TF-IDF + FinancES", train + fin)]:
        _, c, m = entrenar_tfidf(tr, val)
        m.fit([f["x"] for f in tr + val], [f["y"] for f in tr + val])
        p = np.array([sig[k] for k in m.predict(xh)])
        print(f"{nombre}: macro-F1 {f1_score(yh, p, average='macro'):.3f} · kappa {cohen_kappa_score(yh, p):.3f}")
