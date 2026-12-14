"""Entrena y compara clasificadores de titulares financieros (relevancia + sentimiento).

Clases: no_relevante, negativo, neutro, positivo (etiquetas de etiquetas_claude.csv,
generadas con guia_etiquetado.md).

Separación temporal por sesión:
  entrenamiento  < 2026-07-15
  validación     2026-07-15 .. 2026-09-09  (elige hiperparámetros / época)
  prueba         >= 2026-09-10             (solo se mira al final)

Uso: .venv/bin/python entrenar.py
Salidas: modelo_tfidf.joblib, modelo_beto/, resultados.md
"""
import csv
import random
import time
from pathlib import Path

import joblib
import numpy as np
import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.pipeline import FeatureUnion, Pipeline
from transformers import AutoModelForSequenceClassification, AutoTokenizer

AQUI = Path(__file__).parent
DATOS = AQUI.parent / "etiquetado" / "etiquetas_claude.csv"
CLASES = ["no_relevante", "negativo", "neutro", "positivo"]
EMPRESAS = {
    "BSANTANDER.SN": "Santander", "CCU.SN": "CCU", "CENCOSUD.SN": "Cencosud",
    "CHILE.SN": "Banco de Chile", "CMPC.SN": "CMPC", "COPEC.SN": "Copec",
    "ENELCHILE.SN": "Enel Chile", "FALABELLA.SN": "Falabella", "LTM.SN": "Latam",
    "SQM-B.SN": "SQM",
}
CORTE_VAL, CORTE_TEST = "2026-07-15", "2026-09-10"
BASE = "dccuchile/bert-base-spanish-wwm-cased"
SEMILLA = 13
DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def texto(empresa, titulo):
    # La empresa va delante porque la relevancia y el sentimiento son para ESA empresa.
    return f"{empresa}: {titulo}"


def clase(rel, sen):
    if rel == 0:
        return 0
    return {-1: 1, 0: 2, 1: 3}[sen]


def cargar():
    filas = list(csv.DictReader(open(DATOS, encoding="utf-8")))
    for f in filas:
        f["x"] = texto(EMPRESAS[f["ticker"]], f["titulo"])
        f["y"] = clase(int(f["relevante"]), int(f["sentimiento"]))
    test = [f for f in filas if f["sesion"] >= CORTE_TEST]
    titulos_test = {f["titulo"] for f in test}
    resto = [f for f in filas if f["sesion"] < CORTE_TEST and f["titulo"] not in titulos_test]
    val = [f for f in resto if f["sesion"] >= CORTE_VAL]
    train = [f for f in resto if f["sesion"] < CORTE_VAL]  # incluye las 42 sin sesión
    return train, val, test


def reporte(nombre, y, p, n_clases=4):
    etiquetas = list(range(n_clases))
    nombres = CLASES if n_clases == 4 else CLASES[1:]
    return (
        f"### {nombre}\n\nMacro-F1: **{f1_score(y, p, average='macro', labels=etiquetas):.3f}**\n\n"
        f"```\n{classification_report(y, p, labels=etiquetas, target_names=nombres, digits=3, zero_division=0)}"
        f"Matriz de confusión (filas = real, columnas = predicho; orden {nombres}):\n"
        f"{confusion_matrix(y, p, labels=etiquetas)}\n```\n"
    )


def sub_metricas(y, p):
    """Relevancia (binaria) y sentimiento solo en las relevantes según la etiqueta real."""
    y, p = np.array(y), np.array(p)
    f1_rel = f1_score(y != 0, p != 0)
    m = y != 0
    # si el modelo dijo no_relevante a una relevante, cuenta como neutro para el sentimiento
    ps = np.where(p[m] == 0, 2, p[m])
    f1_sen = f1_score(y[m], ps, average="macro", labels=[1, 2, 3])
    return f1_rel, f1_sen


# ---------------------------------------------------------------- TF-IDF
def entrenar_tfidf(train, val):
    mejor = None
    for c in [0.5, 1, 2, 5, 10, 20]:
        modelo = Pipeline([
            ("vec", FeatureUnion([
                ("pal", TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True, lowercase=True)),
                ("car", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True)),
            ])),
            ("lr", LogisticRegression(C=c, max_iter=3000, class_weight="balanced")),
        ])
        modelo.fit([f["x"] for f in train], [f["y"] for f in train])
        f1 = f1_score([f["y"] for f in val], modelo.predict([f["x"] for f in val]), average="macro")
        print(f"  TF-IDF C={c}: macro-F1 val {f1:.3f}")
        if mejor is None or f1 > mejor[0]:
            mejor = (f1, c, modelo)
    return mejor


# ---------------------------------------------------------------- BETO
def lotes(filas, tam, mezclar=False):
    idx = list(range(len(filas)))
    if mezclar:
        random.shuffle(idx)
    for i in range(0, len(idx), tam):
        yield [filas[j] for j in idx[i:i + tam]]


def predecir_beto(modelo, tok, textos, tam=64):
    modelo.eval()
    probs = []
    with torch.no_grad():
        for i in range(0, len(textos), tam):
            enc = tok(textos[i:i + tam], padding=True, truncation=True, max_length=64, return_tensors="pt").to(DEV)
            probs.append(torch.softmax(modelo(**enc).logits, -1).cpu().numpy())
    return np.concatenate(probs)


def entrenar_beto(train, val, epocas=5, lr=3e-5, tam=16):
    random.seed(SEMILLA); np.random.seed(SEMILLA); torch.manual_seed(SEMILLA)
    tok = AutoTokenizer.from_pretrained(BASE)
    modelo = AutoModelForSequenceClassification.from_pretrained(
        BASE, num_labels=4, id2label=dict(enumerate(CLASES)), label2id={c: i for i, c in enumerate(CLASES)}).to(DEV)
    # pesos de clase (raíz del inverso de la frecuencia) para no ignorar a los negativos
    cuentas = np.bincount([f["y"] for f in train], minlength=4)
    pesos = torch.tensor((cuentas.sum() / cuentas) ** 0.5, dtype=torch.float)
    pesos = pesos / pesos.mean()
    perdida = torch.nn.CrossEntropyLoss(weight=pesos.to(DEV))
    opt = torch.optim.AdamW(modelo.parameters(), lr=lr, weight_decay=0.01)
    pasos = epocas * ((len(train) + tam - 1) // tam)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, s / (0.1 * pasos)) * max(0.0, (pasos - s) / (0.9 * pasos)))
    mejor = (-1, None, None)
    for ep in range(1, epocas + 1):
        modelo.train(); t0 = time.time(); total = 0
        for lote in lotes(train, tam, mezclar=True):
            enc = tok([f["x"] for f in lote], padding=True, truncation=True, max_length=64, return_tensors="pt").to(DEV)
            loss = perdida(modelo(**enc).logits, torch.tensor([f["y"] for f in lote], device=DEV))
            loss.backward(); torch.nn.utils.clip_grad_norm_(modelo.parameters(), 1.0)
            opt.step(); sched.step(); opt.zero_grad(); total += loss.item() * len(lote)
        pv = predecir_beto(modelo, tok, [f["x"] for f in val]).argmax(1)
        f1 = f1_score([f["y"] for f in val], pv, average="macro")
        print(f"  BETO época {ep}: pérdida {total / len(train):.3f} | macro-F1 val {f1:.3f} | {time.time() - t0:.0f} s")
        if f1 > mejor[0]:
            mejor = (f1, ep, {k: v.detach().cpu().clone() for k, v in modelo.state_dict().items()})
    modelo.load_state_dict(mejor[2])
    return mejor[0], mejor[1], modelo, tok


def main():
    torch.set_num_threads(16)
    train, val, test = cargar()
    dist = lambda fs: dict(zip(CLASES, np.bincount([f["y"] for f in fs], minlength=4).tolist()))
    print(f"train {len(train)} {dist(train)}\nval {len(val)} {dist(val)}\ntest {len(test)} {dist(test)}")
    yt = [f["y"] for f in test]

    print("TF-IDF + regresión logística")
    f1v_t, c, tfidf = entrenar_tfidf(train, val)
    # reentrena con train+val y el C elegido
    tfidf.fit([f["x"] for f in train + val], [f["y"] for f in train + val])
    joblib.dump(tfidf, AQUI / "modelo_tfidf.joblib")
    pt_tfidf = tfidf.predict([f["x"] for f in test])

    print("BETO afinado")
    t0 = time.time()
    f1v_b, ep, beto, tok = entrenar_beto(train, val)
    t_ent = time.time() - t0
    beto.save_pretrained(AQUI / "modelo_beto"); tok.save_pretrained(AQUI / "modelo_beto")
    t0 = time.time()
    pt_beto = predecir_beto(beto, tok, [f["x"] for f in test]).argmax(1)
    ms = (time.time() - t0) / len(test) * 1000

    # BETO-tuits (línea base): no tiene relevancia, así que todo cuenta como relevante
    pt_tuits = [{-1: 1, 0: 2, 1: 3}[int(f["etiqueta_beto"])] for f in test]

    filas_tabla, detalles = [], []
    for nombre, p in [("A. BETO-tuits (actual)", pt_tuits), ("C. TF-IDF + reg. logística", pt_tfidf),
                      ("F. BETO afinado (destilado)", pt_beto)]:
        f1 = f1_score(yt, p, average="macro", labels=[0, 1, 2, 3])
        f1r, f1s = sub_metricas(yt, p)
        filas_tabla.append(f"| {nombre} | {f1:.3f} | {f1r:.3f} | {f1s:.3f} |")
        detalles.append(reporte(nombre, yt, p))

    md = f"""# Clasificador de titulares: resultados

Generado por `entrenar.py` el {time.strftime('%Y-%m-%d %H:%M')}. Etiquetas: `etiquetas_claude.csv`
(etiquetadas por Claude con `guia_etiquetado.md`).

**Ojo:** la prueba mide acuerdo con las etiquetas de Claude, no con humanos. La validez real
se mide con `muestra_humana.csv` cuando los autores la etiqueten.

## Datos (separación temporal)

| Conjunto | Período | Titulares | Clases {CLASES} |
|---|---|---|---|
| Entrenamiento | < {CORTE_VAL} | {len(train)} | {list(dist(train).values())} |
| Validación | {CORTE_VAL} a {CORTE_TEST} | {len(val)} | {list(dist(val).values())} |
| Prueba | ≥ {CORTE_TEST} | {len(test)} | {list(dist(test).values())} |

Se sacaron de entrenamiento y validación los titulares idénticos a alguno de prueba.

## Resumen en prueba

| Modelo | Macro-F1 (4 clases) | F1 relevancia | Macro-F1 sentimiento (solo relevantes) |
|---|---|---|---|
{chr(10).join(filas_tabla)}

- TF-IDF: C = {c} (macro-F1 validación {f1v_t:.3f}); reentrenado con entrenamiento + validación.
- BETO (`{BASE}`): mejor época {ep} (macro-F1 validación {f1v_b:.3f}); entrenamiento {t_ent / 60:.1f} min en CPU;
  inferencia {ms:.1f} ms por titular en CPU.
- BETO-tuits no clasifica relevancia: todo lo trata como relevante.

## Detalle por modelo

{chr(10).join(detalles)}
"""
    (AQUI / "resultados.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
