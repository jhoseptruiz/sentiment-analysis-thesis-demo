"""Evalúa etiquetas de Claude v2 y modelos v2 contra la muestra nueva de 100 (etiquetada por un humano)."""
import csv, sys
import numpy as np, torch
from sklearn.metrics import cohen_kappa_score, f1_score, confusion_matrix
from transformers import AutoModelForSequenceClassification, AutoTokenizer
sys.path.insert(0, ".")
import entrenar as E, datos_v2 as D

H = list(csv.reader(open("../etiquetado/muestra_nueva_100_etiquetada.csv", encoding="utf-8-sig"), delimiter=";"))[1:]
K = {r["id"]: r for r in csv.DictReader(open("../etiquetado/muestra_nueva_100_clave.csv", encoding="utf-8"))}
yh = np.array([int(r[4]) if r[3].strip() == "1" else 0 for r in H])          # señal humana
xs = [f"{K[r[0]]['empresa']}: {K[r[0]]['titulo']}" for r in H]
SIG = np.array([0, -1, 0, 1])
pred = {"Etiquetas Claude v2 (anotadores)": SIG[np.array([int(K[r[0]]["y_claude"]) for r in H])]}
for m in ["beto_finances", "finbert", "beto"]:
    p = f"modelo_v2_{m}"; tok = AutoTokenizer.from_pretrained(p); mod = AutoModelForSequenceClassification.from_pretrained(p).to(E.DEV)
    pred[f"Modelo v2 {m}"] = SIG[E.predecir_beto(mod, tok, xs).argmax(1)]; del mod; torch.cuda.empty_cache()
tr, va, _ = D.cargar()
_, _, tf = E.entrenar_tfidf(tr, va); tf.fit([f["x"] for f in tr + va], [f["y"] for f in tr + va])
pred["Modelo v2 tfidf"] = SIG[tf.predict(xs)]
rng = np.random.default_rng(13); B = [rng.integers(0, 100, 100) for _ in range(2000)]
fs = lambda y, p: f1_score(y, p, average="macro", labels=[-1, 0, 1])
print(f"\nHumano: negativos {sum(yh==-1)} · cero {sum(yh==0)} · positivos {sum(yh==1)}")
print(f"{'':36} F1 señal (IC95)          kappa   acuerdo")
for n, p in pred.items():
    v = np.percentile([fs(yh[k], p[k]) for k in B], [2.5, 97.5])
    print(f"{n:36} {fs(yh,p):.3f} ({v[0]:.3f}–{v[1]:.3f})   {cohen_kappa_score(yh,p):.3f}   {np.mean(yh==p):.0%}")
print("\nMatriz Claude v2 vs humano (filas humano −1/0/+1):\n", confusion_matrix(yh, pred["Etiquetas Claude v2 (anotadores)"], labels=[-1,0,1]))
print("Matriz BETO+FinancES v2 vs humano:\n", confusion_matrix(yh, pred["Modelo v2 beto_finances"], labels=[-1,0,1]))
c = pred["Etiquetas Claude v2 (anotadores)"]
print("\nDesacuerdos Claude v2 vs humano (humano → Claude):")
for r, a, b in zip(H, yh, c):
    if a != b: print(f"  {r[0]} {a:+d} → {b:+d}  {K[r[0]]['empresa'][:12]:12} {K[r[0]]['titulo'][:95]}")
