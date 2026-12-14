"""Predicciones fuera de muestra (ventana expansiva) de BETO+FinancES v2 para la prueba de la señal.

Por cada semestre desde 2025-01, se entrena SOLO con titulares anteriores al semestre (10% final como validación
para elegir la época) y se predicen los titulares del semestre. Nada del futuro entra al modelo.
Salida: predicciones_oof.csv (un titular por fila, con probabilidades de las 4 clases y la etiqueta de Claude).
"""
import csv
import sys
import time
from pathlib import Path

import numpy as np
import torch

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import datos_v2 as D  # noqa: E402
import entrenar as E  # noqa: E402

BLOQUES = [("2025-01-01", "2025-07-01"), ("2025-07-01", "2026-01-01"),
           ("2026-01-01", "2026-07-01"), ("2026-07-01", "2099-01-01")]


def corpus():
    """Todos los titulares etiquetados, con hora de publicación (los originales la toman de noticias.csv)."""
    pub = {}
    ruta = Path.home() / "pruebas_senal" / "resultados_2026-11-21_0234" / "noticias.csv"
    for r in csv.DictReader(open(ruta, encoding="utf-8-sig")):
        pub[(r["ticker"], r["titulo"])] = r["publicado_utc"]
    filas = D.originales_v21()
    for f in filas:
        f["publicado_utc"] = pub.get((f["ticker"], f["titulo"]))
    amp = list(csv.DictReader(open(D.ETQ / "ampliacion" / "etiquetas_ampliacion.csv", encoding="utf-8")))
    for f, r in zip(D.ampliacion(), amp):
        f["publicado_utc"] = r["publicado_utc"]
        filas.append(f)
    vistos, out = set(), []
    for f in filas:
        f["x"] = f"{f['empresa']}: {f['titulo']}"
        clave = (f["ticker"], D.norm(f["titulo"]))
        if clave in vistos or not f["publicado_utc"]:
            continue
        vistos.add(clave); out.append(f)
    return out


def main():
    torch.set_num_threads(8)
    filas = corpus()
    print(f"{len(filas)} titulares con hora de publicación · dispositivo {E.DEV}", flush=True)
    salida = []
    for ini, fin in BLOQUES:
        t0 = time.time()
        antes = sorted([f for f in filas if f["fecha"] < ini], key=lambda f: f["fecha"])
        corte = int(len(antes) * 0.9)
        train, val = antes[:corte], antes[corte:]
        bloque = [f for f in filas if ini <= f["fecha"] < fin]
        E.BASE = str(AQUI / "modelo_beto_finances_etapa1")
        f1v, ep, m, tok = E.entrenar_beto(train, val, epocas=4)
        P = E.predecir_beto(m, tok, [f["x"] for f in bloque])
        for f, p in zip(bloque, P):
            salida.append({"ticker": f["ticker"], "empresa": f["empresa"], "titulo": f["titulo"],
                           "publicado_utc": f["publicado_utc"], "fecha": f["fecha"], "y_claude": f["y"],
                           "p_norel": p[0], "p_neg": p[1], "p_neu": p[2], "p_pos": p[3], "bloque": ini})
        print(f"bloque {ini}: entrenado con {len(train)} (+{len(val)} val, mejor época {ep}, F1 val {f1v:.3f}) · "
              f"predice {len(bloque)} · {(time.time() - t0) / 60:.1f} min", flush=True)
        del m; torch.cuda.empty_cache()
    with open(AQUI / "predicciones_oof.csv", "w", newline="", encoding="utf-8") as g:
        w = csv.DictWriter(g, list(salida[0])); w.writeheader(); w.writerows(salida)
    print(f"listo: {len(salida)} predicciones fuera de muestra")


if __name__ == "__main__":
    main()
