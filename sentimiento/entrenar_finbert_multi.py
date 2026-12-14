"""Prueba O: afinar el FinBERT multilingüe (Kenpache/finbert-multilingual-v2, Apache 2.0) con nuestros titulares.
Se conserva su cabeza de sentimiento (neg/neu/pos) y se agrega la clase no_relevante."""
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import cohen_kappa_score, f1_score
from transformers import AutoModelForSequenceClassification, AutoTokenizer

sys.path.insert(0, ".")
import entrenar as E  # noqa: E402
from aumentar_finances import muestra  # noqa: E402

BASE = "Kenpache/finbert-multilingual-v2"
SALIDA = Path(__file__).parent / "modelo_finbert_multi"


def crear():
    tok = AutoTokenizer.from_pretrained(BASE)
    m = AutoModelForSequenceClassification.from_pretrained(BASE)
    viejo = m.classifier
    nuevo = torch.nn.Linear(viejo.in_features, 4)
    with torch.no_grad():
        # orden nuestro: no_relevante, negativo, neutro, positivo  ·  orden de Kenpache: negative, neutral, positive
        nuevo.weight[1:] = viejo.weight
        nuevo.bias[1:] = viejo.bias
        nuevo.weight[0].normal_(0, 0.02)
        nuevo.bias[0] = 0
    m.classifier = nuevo
    m.config.num_labels = 4
    m.config.id2label = dict(enumerate(E.CLASES))
    m.config.label2id = {c: i for i, c in enumerate(E.CLASES)}
    m.num_labels = 4
    return tok, m.to(E.DEV)


def predecir(m, tok, textos, tam=32):
    m.eval(); out = []
    with torch.no_grad():
        for i in range(0, len(textos), tam):
            enc = tok(textos[i:i + tam], padding=True, truncation=True, max_length=64, return_tensors="pt").to(E.DEV)
            out.append(torch.softmax(m(**enc).logits, -1).cpu().numpy())
    return np.concatenate(out)


def main(epocas=4, lr=3e-5, tam=16):
    torch.set_num_threads(8)
    random.seed(E.SEMILLA); np.random.seed(E.SEMILLA); torch.manual_seed(E.SEMILLA)
    train, val, test = E.cargar()
    tok, m = crear()
    cuentas = np.bincount([f["y"] for f in train], minlength=4)
    pesos = torch.tensor((cuentas.sum() / cuentas) ** 0.5, dtype=torch.float)
    perdida = torch.nn.CrossEntropyLoss(weight=(pesos / pesos.mean()).to(E.DEV))
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=0.01)
    pasos = epocas * ((len(train) + tam - 1) // tam)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, s / (0.1 * pasos)) * max(0.0, (pasos - s) / (0.9 * pasos)))
    mejor = (-1, None, None)
    for ep in range(1, epocas + 1):
        m.train(); t0 = time.time()
        for lote in E.lotes(train, tam, mezclar=True):
            enc = tok([f["x"] for f in lote], padding=True, truncation=True, max_length=64, return_tensors="pt").to(E.DEV)
            loss = perdida(m(**enc).logits, torch.tensor([f["y"] for f in lote], device=E.DEV))
            loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
            opt.step(); sched.step(); opt.zero_grad()
        f1 = f1_score([f["y"] for f in val], predecir(m, tok, [f["x"] for f in val]).argmax(1), average="macro")
        print(f"  época {ep}: macro-F1 val {f1:.3f} ({time.time() - t0:.0f} s)", flush=True)
        if f1 > mejor[0]:
            mejor = (f1, ep, {k: v.detach().cpu().clone() for k, v in m.state_dict().items()})
    m.load_state_dict(mejor[2])
    m.save_pretrained(SALIDA); tok.save_pretrained(SALIDA)
    pt = predecir(m, tok, [f["x"] for f in test]).argmax(1)
    print(f"Mejor época {mejor[1]}. Prueba temporal (etiquetas Claude): macro-F1 4 clases "
          f"{f1_score([f['y'] for f in test], pt, average='macro'):.3f} (BETO afinado: 0.675)")
    H = muestra()
    por_id = {int(f["id"]): f for f in train + val + test}
    ph = predecir(m, tok, [por_id[i]["x"] for i in H.id]).argmax(1)
    sig = np.array([{0: 0, 1: -1, 2: 0, 3: 1}[c] for c in ph])
    yh = np.where(H.r == 1, H.s, 0)
    print(f"Muestra humana, aporte a la señal: macro-F1 {f1_score(yh, sig, average='macro'):.3f} · "
          f"kappa {cohen_kappa_score(yh, sig):.3f}  (BETO afinado 0.642 · 0.455; Kenpache sin afinar + relevancia BETO 0.697 · 0.531)")
    np.save(SALIDA / "pred_muestra.npy", sig)


if __name__ == "__main__":
    main()
