"""Clasifica titulares para una empresa: relevancia y sentimiento.

Uso como módulo:
    from clasificar import clasificar
    clasificar([("Falabella", "Falabella eleva 18% su utilidad del tercer trimestre")])
    -> [{'clase': 'positivo', 'relevante': 1, 'sentimiento': 1, 'confianza': 0.97}]

Uso por consola:
    .venv/bin/python clasificar.py "SQM" "SQM no alcanza estimados de ganancias"
"""
import sys
from functools import lru_cache
from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

MODELO = Path(__file__).parent / "modelo_beto"
SENTIMIENTO = {"no_relevante": 0, "negativo": -1, "neutro": 0, "positivo": 1}


@lru_cache(maxsize=1)
def _cargar():
    tok = AutoTokenizer.from_pretrained(MODELO)
    modelo = AutoModelForSequenceClassification.from_pretrained(MODELO).eval()
    return tok, modelo


def clasificar(pares, tam=64):
    """pares: lista de (empresa, titulo). Devuelve una lista de dicts en el mismo orden."""
    tok, modelo = _cargar()
    textos = [f"{empresa}: {titulo}" for empresa, titulo in pares]
    salida = []
    with torch.no_grad():
        for i in range(0, len(textos), tam):
            enc = tok(textos[i:i + tam], padding=True, truncation=True, max_length=64, return_tensors="pt")
            probs = torch.softmax(modelo(**enc).logits, -1)
            for p in probs:
                k = int(p.argmax())
                c = modelo.config.id2label[k]
                salida.append({"clase": c, "relevante": int(c != "no_relevante"),
                               "sentimiento": SENTIMIENTO[c], "confianza": round(float(p[k]), 3)})
    return salida


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(clasificar([(sys.argv[1], sys.argv[2])])[0])
