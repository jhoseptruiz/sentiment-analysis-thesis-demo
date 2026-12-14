"""Entrena con el corpus v2 (12.085 titulares) y evalúa en la prueba temporal y en la muestra humana.

  python entrenar_v2.py tfidf | beto | beto_finances | finbert

- beto:           dccuchile/bert-base-spanish-wwm-cased
- beto_finances:  parte de modelo_beto_finances_etapa1 (1 época con FinancES)
- finbert:        Kenpache/finbert-multilingual-v2 con el vocabulario (embeddings) congelado para caber en 4 GB
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import cohen_kappa_score, f1_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import datos_v2 as D  # noqa: E402
import entrenar as E  # noqa: E402
from aumentar_finances import muestra  # noqa: E402

AQUI = Path(__file__).resolve().parent
SIG = np.array([0, -1, 0, 1])  # no_relevante, negativo, neutro, positivo → aporte a la señal


def evaluar(nombre, pred_test, test, pred_h, yh):
    yt = np.array([f["y"] for f in test])
    rng = np.random.default_rng(13)
    def ic(y, p, fn):
        v = [fn(y[k], p[k]) for k in (rng.integers(0, len(y), len(y)) for _ in range(1000))]
        return np.percentile(v, [2.5, 97.5])
    f4 = lambda y, p: f1_score(y, p, average="macro", labels=[0, 1, 2, 3])
    fs = lambda y, p: f1_score(y, p, average="macro")
    ph = SIG[pred_h]
    r = {"modelo": nombre,
         "test_f1_4": f4(yt, pred_test), "test_n": len(yt),
         "humano_f1_señal": fs(yh, ph), "humano_kappa_señal": cohen_kappa_score(yh, ph),
         "humano_ic_f1_señal": list(ic(yh, ph, fs))}
    print(f"\n== {nombre}\nPrueba temporal (etiquetas Claude v2, n={len(yt)}): macro-F1 4 clases {r['test_f1_4']:.3f}")
    print(f"Muestra humana, aporte a la señal: macro-F1 {r['humano_f1_señal']:.3f} "
          f"(IC95 {r['humano_ic_f1_señal'][0]:.3f}–{r['humano_ic_f1_señal'][1]:.3f}) · kappa {r['humano_kappa_señal']:.3f}")
    print("Referencias (corpus anterior): BETO afinado 0.642 · 0.455 | BETO+FinancES 0.698 · 0.574 | FinBERT sin afinar + relevancia BETO 0.697 · 0.531")
    with open(AQUI / "resultados_v2.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
    np.save(AQUI / f"pred_humano_v2_{nombre}.npy", pred_h)


def main(modo):
    torch.set_num_threads(8)
    train, val, test = D.cargar()
    print(f"entrenamiento {len(train)} · validación {len(val)} · prueba {len(test)} · dispositivo {E.DEV}")
    H = muestra()
    por_id = {f["id_original"]: f for f in train + val + test if f["id_original"] is not None}
    faltan = [i for i in H.id if int(i) not in por_id]
    assert not faltan, f"titulares humanos fuera del corpus: {faltan[:5]}"
    assert not any(f["id_original"] in set(int(i) for i in H.id) for f in train + val), "muestra humana en entrenamiento"
    xh = [por_id[int(i)]["x"] for i in H.id]
    yh = np.where(H.r == 1, H.s, 0)
    t0 = time.time()
    if modo == "tfidf":
        f1v, c, m = E.entrenar_tfidf(train, val)
        m.fit([f["x"] for f in train + val], [f["y"] for f in train + val])
        evaluar("tfidf", m.predict([f["x"] for f in test]), test, m.predict(xh), yh)
        return
    if modo in ("beto", "beto_finances"):
        E.BASE = str(AQUI / "modelo_beto_finances_etapa1") if modo == "beto_finances" else "dccuchile/bert-base-spanish-wwm-cased"
        f1v, ep, m, tok = E.entrenar_beto(train, val, epocas=4)
        print(f"mejor época {ep} (macro-F1 val {f1v:.3f}) · {(time.time() - t0) / 60:.1f} min")
        m.save_pretrained(AQUI / f"modelo_v2_{modo}"); tok.save_pretrained(AQUI / f"modelo_v2_{modo}")
        pred = lambda xs: E.predecir_beto(m, tok, xs).argmax(1)
    elif modo == "finbert":
        import entrenar_finbert_multi as F
        tok, m = F.crear()
        for p in m.model.embeddings.parameters():
            p.requires_grad = False
        E_cuentas = np.bincount([f["y"] for f in train], minlength=4)
        pesos = torch.tensor((E_cuentas.sum() / E_cuentas) ** 0.5, dtype=torch.float)
        perdida = torch.nn.CrossEntropyLoss(weight=(pesos / pesos.mean()).to(E.DEV))
        params = [p for p in m.parameters() if p.requires_grad]
        opt = torch.optim.AdamW(params, lr=3e-5, weight_decay=0.01)
        epocas, tam = 4, 16
        pasos = epocas * ((len(train) + tam - 1) // tam)
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, s / (0.1 * pasos)) * max(0.0, (pasos - s) / (0.9 * pasos)))
        mejor = (-1, None, None)
        E.random.seed(E.SEMILLA); torch.manual_seed(E.SEMILLA)
        for ep in range(1, epocas + 1):
            m.train(); te = time.time()
            for lote in E.lotes(train, tam, mezclar=True):
                enc = tok([f["x"] for f in lote], padding=True, truncation=True, max_length=64, return_tensors="pt").to(E.DEV)
                loss = perdida(m(**enc).logits, torch.tensor([f["y"] for f in lote], device=E.DEV))
                loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0)
                opt.step(); sched.step(); opt.zero_grad()
            f1 = f1_score([f["y"] for f in val], F.predecir(m, tok, [f["x"] for f in val]).argmax(1), average="macro")
            print(f"  época {ep}: macro-F1 val {f1:.3f} ({time.time() - te:.0f} s)", flush=True)
            if f1 > mejor[0]:
                mejor = (f1, ep, {k: v.detach().cpu().clone() for k, v in m.state_dict().items()})
        m.load_state_dict(mejor[2])
        print(f"mejor época {mejor[1]} · {(time.time() - t0) / 60:.1f} min")
        m.save_pretrained(AQUI / "modelo_v2_finbert"); tok.save_pretrained(AQUI / "modelo_v2_finbert")
        pred = lambda xs: F.predecir(m, tok, xs).argmax(1)
    evaluar(modo, pred([f["x"] for f in test]), test, pred(xh), yh)


if __name__ == "__main__":
    main(sys.argv[1])
