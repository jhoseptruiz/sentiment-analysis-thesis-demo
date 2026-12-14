"""Prueba N: BETO en dos etapas. (1) 1 época con FinancES (sentimiento hacia la entidad, 3 clases)
para que aprenda vocabulario financiero en español; (2) afinado con nuestros titulares (4 clases).
Se evalúa contra la prueba temporal (etiquetas Claude) y contra la muestra humana."""
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import cohen_kappa_score, f1_score
from transformers import AutoModelForSequenceClassification, AutoTokenizer

sys.path.insert(0, ".")
import entrenar as E  # noqa: E402
from aumentar_finances import finances, muestra  # noqa: E402

AQUI = Path(__file__).parent
ETAPA1 = AQUI / "modelo_beto_finances_etapa1"
FINAL = AQUI / "modelo_beto_finances"


def etapa1():
    random.seed(E.SEMILLA); torch.manual_seed(E.SEMILLA)
    tok = AutoTokenizer.from_pretrained(E.BASE)
    m = AutoModelForSequenceClassification.from_pretrained(
        E.BASE, num_labels=4, id2label=dict(enumerate(E.CLASES)), label2id={c: i for i, c in enumerate(E.CLASES)}).to(E.DEV)
    datos = finances()
    opt = torch.optim.AdamW(m.parameters(), lr=3e-5, weight_decay=0.01)
    pasos = (len(datos) + 15) // 16
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, s / (0.1 * pasos)) * max(0.0, (pasos - s) / (0.9 * pasos)))
    m.train(); t0 = time.time()
    for k, lote in enumerate(E.lotes(datos, 16, mezclar=True)):
        enc = tok([f["x"] for f in lote], padding=True, truncation=True, max_length=64, return_tensors="pt").to(E.DEV)
        loss = torch.nn.functional.cross_entropy(m(**enc).logits, torch.tensor([f["y"] for f in lote], device=E.DEV))
        loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
        opt.step(); sched.step(); opt.zero_grad()
        if k % 100 == 0:
            print(f"  etapa 1: lote {k}/{pasos} pérdida {loss.item():.3f} ({time.time() - t0:.0f} s)", flush=True)
    m.save_pretrained(ETAPA1); tok.save_pretrained(ETAPA1)


def main():
    torch.set_num_threads(8)
    if not ETAPA1.exists():
        etapa1()
    train, val, test = E.cargar()
    E.BASE = str(ETAPA1)  # la etapa 2 parte desde el modelo de la etapa 1
    f1v, ep, m, tok = E.entrenar_beto(train, val, epocas=4)
    m.save_pretrained(FINAL); tok.save_pretrained(FINAL)
    pt = E.predecir_beto(m, tok, [f["x"] for f in test]).argmax(1)
    print(f"Prueba temporal (etiquetas Claude): macro-F1 4 clases {f1_score([f['y'] for f in test], pt, average='macro'):.3f} "
          f"(BETO afinado sin FinancES: 0.675)")
    H = muestra()
    por_id = {int(f["id"]): f for f in train + val + test}
    ph = E.predecir_beto(m, tok, [por_id[i]["x"] for i in H.id]).argmax(1)
    sig = np.array([{0: 0, 1: -1, 2: 0, 3: 1}[c] for c in ph])
    yh = np.where(H.r == 1, H.s, 0)
    print(f"Muestra humana, aporte a la señal: macro-F1 {f1_score(yh, sig, average='macro'):.3f} · "
          f"kappa {cohen_kappa_score(yh, sig):.3f} (BETO afinado sin FinancES: 0.642 · 0.455)")


if __name__ == "__main__":
    main()
