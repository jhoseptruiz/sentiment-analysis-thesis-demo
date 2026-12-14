"""Compara modelos ya publicados (sin entrenar) y combinaciones contra la muestra humana.

Métrica principal: aporte a la señal (+1 / 0 / −1), donde no relevante y neutro valen 0.
Uso: .venv/bin/python comparar_modelos.py ../etiquetado/muestra_humana_anotador1.csv
"""
import gc
import json
import re
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import cohen_kappa_score, f1_score
from transformers import pipeline

sys.path.insert(0, str(Path(__file__).parent))
from clasificar import clasificar  # noqa: E402
from entrenar import EMPRESAS, texto  # noqa: E402

torch.set_num_threads(8)
AQUI = Path(__file__).parent
CACHE = AQUI / "predicciones_modelos.json"


def a_signo(etiqueta):
    e = etiqueta.lower()
    if e.startswith("pos") or e in {"label_2"}:
        return 1
    if e.startswith("neg") or e in {"label_0"}:
        return -1
    return 0


def cargar_muestra(ruta):
    H = pd.read_csv(ruta, sep=";", encoding="utf-8-sig")
    H.columns = ["id", "emp", "titulo", "r", "s"]
    C = pd.read_csv(AQUI.parent / "etiquetado" / "etiquetas_claude.csv")
    H = H.merge(C[["id", "ticker", "etiqueta_beto", "relevante", "sentimiento"]], on="id")
    H["empresa"] = H.ticker.map(EMPRESAS)
    H["h"] = np.where(H.r == 1, H.s, 0)
    return H


def clasificador(nombre, textos, **kw):
    clf = pipeline("text-classification", model=nombre, truncation=True, **kw)
    out = [a_signo(r["label"]) for r in clf(textos, batch_size=16)]
    del clf
    gc.collect()
    return out


def traducir_finbert(titulos):
    from transformers import MarianMTModel, MarianTokenizer
    tok = MarianTokenizer.from_pretrained("Helsinki-NLP/opus-mt-es-en")
    mt = MarianMTModel.from_pretrained("Helsinki-NLP/opus-mt-es-en").eval()
    en = []
    for i in range(0, len(titulos), 16):
        enc = tok(titulos[i:i + 16], return_tensors="pt", padding=True, truncation=True)
        with torch.no_grad():
            g = mt.generate(**enc, max_new_tokens=96)
        en += tok.batch_decode(g, skip_special_tokens=True)
    (AQUI / "titulares_traducidos.txt").write_text("\n".join(en))
    del mt
    gc.collect()
    return clasificador("ProsusAI/finbert", en), en


def nli_cero(empresas, titulos):
    clf = pipeline("zero-shot-classification", model="Recognai/bert-base-spanish-wwm-cased-xnli")
    out = []
    for e, t in zip(empresas, titulos):
        r = clf(t, candidate_labels=["buena", "mala", "sin efecto"],
                hypothesis_template=f"Esta noticia es {{}} para los accionistas de {e}.")
        out.append({"buena": 1, "mala": -1, "sin efecto": 0}[r["labels"][0]])
    del clf
    gc.collect()
    return out


PROMPT = """Eres analista de acciones chilenas. Lee el titular y responde solo con JSON.
Empresa: {empresa}
Titular: {titulo}

1. "relevante": 1 si el titular trata del negocio de {empresa} (resultados, inversiones, compras o ventas de activos, regulación, sanciones, operación, ejecutivos, bolsa); 0 si es otra entidad con el mismo nombre, patrocinio, deporte, beneficencia, promoción al consumidor o mención de pasada.
2. "sentimiento": si es relevante, 1 si un accionista de {empresa} lo leería como bueno, -1 si malo, 0 si neutro o mixto. Si no es relevante, 0.

Responde exactamente: {{"relevante": X, "sentimiento": Y}}"""


def llm_cero(empresas, titulos, modelo="Qwen/Qwen2.5-1.5B-Instruct"):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(modelo)
    m = AutoModelForCausalLM.from_pretrained(modelo, torch_dtype=torch.bfloat16).eval()
    out = []
    for e, t in zip(empresas, titulos):
        msg = [{"role": "user", "content": PROMPT.format(empresa=e, titulo=t)}]
        enc = tok.apply_chat_template(msg, add_generation_prompt=True, return_tensors="pt", return_dict=True)
        with torch.no_grad():
            g = m.generate(**enc, max_new_tokens=24, do_sample=False)
        txt = tok.decode(g[0, enc["input_ids"].shape[1]:], skip_special_tokens=True)
        try:
            d = json.loads(re.search(r"\{.*?\}", txt, re.S).group(0))
            out.append(int(d["sentimiento"]) if int(d["relevante"]) == 1 else 0)
        except Exception:
            out.append(0)
    del m
    gc.collect()
    return out


def main(ruta):
    H = cargar_muestra(ruta)
    pred = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    tiempos = pred.pop("_tiempos", {})

    def correr(nombre, fn):
        if nombre in pred:
            return
        t0 = time.time()
        print(f"  corriendo {nombre} ...", flush=True)
        pred[nombre] = [int(v) for v in fn()]
        tiempos[nombre] = (time.time() - t0) / len(H)
        CACHE.write_text(json.dumps({**pred, "_tiempos": tiempos}))

    x_emp = [texto(e, t) for e, t in zip(H.empresa, H.titulo)]
    correr("Claude (etiquetas)", lambda: np.where(H.relevante == 1, H.sentimiento, 0))
    correr("A. BETO-tuits", lambda: H.etiqueta_beto)
    correr("F. BETO afinado", lambda: [r["sentimiento"] for r in clasificar(list(zip(H.empresa, H.titulo)))])
    correr("_rel_beto_afinado", lambda: [r["relevante"] for r in clasificar(list(zip(H.empresa, H.titulo)))])
    correr("C. TF-IDF", lambda: [{0: 0, 1: -1, 2: 0, 3: 1}[c] for c in
                                 joblib.load(AQUI / "modelo_tfidf.joblib").predict(x_emp)])
    correr("G. bardsai finance-sentiment-es", lambda: clasificador("bardsai/finance-sentiment-es-base", list(H.titulo)))
    correr("H. FinBERT multilingüe (Kenpache)", lambda: clasificador("Kenpache/finbert-multilingual-v2", list(H.titulo)))
    correr("I. Traducción + FinBERT", lambda: traducir_finbert(list(H.titulo))[0])
    correr("J. NLI cero disparos (XNLI)", lambda: nli_cero(H.empresa, H.titulo))
    correr("K. Qwen2.5-1.5B cero disparos", lambda: llm_cero(H.empresa, H.titulo))

    rel = np.array(pred["_rel_beto_afinado"])
    filas = []
    for nombre, p in pred.items():
        if nombre.startswith("_"):
            continue
        variantes = [(nombre, np.array(p))]
        if nombre[0] in "AGHIJ":
            variantes.append((f"   + relevancia de BETO afinado", np.where(rel == 1, p, 0)))
        for n, v in variantes:
            filas.append({"Modelo": n, "Macro-F1": f1_score(H.h, v, average="macro"),
                          "Kappa": cohen_kappa_score(H.h, v), "Exactitud": np.mean(H.h == v),
                          "ms/titular": tiempos.get(nombre, 0) * 1000 if not n.startswith("   ") else np.nan})
    # Ensamble: voto entre BETO afinado, TF-IDF y el mejor modelo externo, con relevancia de BETO afinado
    ext = max([k for k in pred if k[0] in "GHIJK"],
              key=lambda k: f1_score(H.h, np.where(rel == 1, pred[k], 0), average="macro"))
    votos = np.array([pred["F. BETO afinado"], pred["C. TF-IDF"], np.where(rel == 1, pred[ext], 0)])
    ens = np.array([np.bincount(c + 1, minlength=3).argmax() - 1 if len(set(c)) < 3 else c[0] for c in votos.T])
    filas.append({"Modelo": f"L. Ensamble (F + C + {ext.split('.')[0]})", "Macro-F1": f1_score(H.h, ens, average="macro"),
                  "Kappa": cohen_kappa_score(H.h, ens), "Exactitud": np.mean(H.h == ens), "ms/titular": np.nan})
    print(pd.DataFrame(filas).round(3).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
