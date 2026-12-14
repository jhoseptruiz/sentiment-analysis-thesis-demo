"""Mide los clasificadores contra la muestra etiquetada a mano.

Uso:  .venv/bin/python evaluar_humano.py ../etiquetado/muestra_humana.csv
"""
import csv
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, cohen_kappa_score, confusion_matrix, f1_score

sys.path.insert(0, str(Path(__file__).parent))
from clasificar import clasificar  # noqa: E402
from entrenar import CLASES, EMPRESAS, clase, sub_metricas, texto  # noqa: E402

AQUI = Path(__file__).parent
CLAUDE = AQUI.parent / "etiquetado" / "etiquetas_claude.csv"


def leer_humano(ruta):
    filas = list(csv.reader(open(ruta, encoding="utf-8-sig"), delimiter=";"))[1:]
    return {int(f[0]): (int(f[3]), int(f[4])) for f in filas if f and f[0].strip()}


def ic_bootstrap(y, p, n=2000, semilla=13):
    rng = np.random.default_rng(semilla)
    y, p = np.array(y), np.array(p)
    v = [f1_score(y[i], p[i], average="macro", labels=[0, 1, 2, 3])
         for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(v, [2.5, 97.5])


def main(ruta):
    humano = leer_humano(ruta)
    claude = {int(f["id"]): f for f in csv.DictReader(open(CLAUDE, encoding="utf-8"))}
    ids = sorted(humano)
    filas = [claude[i] for i in ids]

    incoherentes = [i for i in ids if humano[i][0] == 0 and humano[i][1] != 0]
    y = [clase(*humano[i]) for i in ids]  # no relevante manda, sea cual sea el sentimiento
    y_claude = [clase(int(f["relevante"]), int(f["sentimiento"])) for f in filas]

    x = [texto(EMPRESAS[f["ticker"]], f["titulo"]) for f in filas]
    p_tuits = [{-1: 1, 0: 2, 1: 3}[int(f["etiqueta_beto"])] for f in filas]
    p_tfidf = list(joblib.load(AQUI / "modelo_tfidf.joblib").predict(x))
    p_beto = [CLASES.index(r["clase"]) for r in
              clasificar([(EMPRESAS[f["ticker"]], f["titulo"]) for f in filas])]

    print(f"Titulares: {len(ids)}")
    print("Clases humanas:", dict(zip(CLASES, np.bincount(y, minlength=4).tolist())))
    print(f"No relevantes con sentimiento distinto de 0: {len(incoherentes)} (se cuentan como no relevantes)\n")

    print("| Comparación | Macro-F1 4 clases (IC 95%) | Exactitud | Kappa | F1 relevancia | Macro-F1 sentimiento |")
    print("|---|---|---|---|---|---|")
    for nombre, p in [("Etiquetas de Claude", y_claude), ("A. BETO-tuits", p_tuits),
                      ("C. TF-IDF + reg. logística", p_tfidf), ("F. BETO afinado", p_beto)]:
        f1 = f1_score(y, p, average="macro", labels=[0, 1, 2, 3])
        lo, hi = ic_bootstrap(y, p)
        fr, fs = sub_metricas(y, p)
        print(f"| {nombre} | {f1:.3f} ({lo:.2f}–{hi:.2f}) | {accuracy_score(y, p):.3f} | "
              f"{cohen_kappa_score(y, p):.3f} | {fr:.3f} | {fs:.3f} |")

    print("\nMatriz BETO afinado (filas = humano, columnas = modelo; orden", CLASES, ")")
    print(confusion_matrix(y, p_beto, labels=[0, 1, 2, 3]))
    print("\nMatriz Claude vs humano")
    print(confusion_matrix(y, y_claude, labels=[0, 1, 2, 3]))

    print("\nDesacuerdos Claude vs humano (humano → Claude):")
    for i, f, a, b in zip(ids, filas, y, y_claude):
        if a != b:
            print(f"  {i:5d} {CLASES[a]:>12} → {CLASES[b]:<12} {f['titulo'][:95]}")


if __name__ == "__main__":
    main(sys.argv[1])
