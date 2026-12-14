"""Corpus v2: los 2.351 titulares originales re-etiquetados con la guía v2.1 + los 9.734 de la ampliación (v2).

Separación temporal (fecha de publicación en hora de Chile, o la sesión en los originales):
  entrenamiento < 2026-07-15 ≤ validación < 2026-09-10 ≤ prueba
La prueba conserva el corte anterior para que la muestra humana (200 titulares, todos ≥ 2026-09-10) siga
fuera del entrenamiento. Se sacan de entrenamiento y validación los títulos (normalizados) que aparecen en prueba,
y de entrenamiento los que aparecen en validación.
"""
import csv
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

AQUI = Path(__file__).resolve().parent
ETQ = AQUI.parent / "etiquetado"
sys.path.insert(0, str(ETQ))
sys.path.insert(0, str(AQUI))
from lotes_ampliacion import leer_etiq  # noqa: E402
from recolectar_noticias import EMISORES, norm  # noqa: E402

CORTE_VAL, CORTE_TEST = "2026-07-15", "2026-09-10"
CLASES = ["no_relevante", "negativo", "neutro", "positivo"]
COD = {"x": 0, "-": 1, "0": 2, "+": 3}
CL = ZoneInfo("America/Santiago")


def originales_v21():
    """Los 2.351 originales con las etiquetas v2.1 (ampliacion/relabel/lote_RN.etiq)."""
    R = ETQ / "ampliacion" / "relabel"
    out = []
    for p in sorted(R.glob("lote_R*.csv")):
        filas = list(csv.DictReader(open(p, encoding="utf-8")))
        cods = leer_etiq(p.with_suffix(".etiq"), len(filas))
        if None in cods:
            raise ValueError(f"{p.name}: incompleto")
        for r, c in zip(filas, cods):
            out.append({"id": f"o{r['id']}", "id_original": int(r["id"]), "ticker": r["ticker"],
                        "empresa": EMISORES[r["ticker"]][0], "titulo": r["titulo"],
                        "fecha": r["sesion"] or "2025-11-26", "y": COD[c], "origen": "original"})
    return out


def ampliacion():
    out = []
    for r in csv.DictReader(open(ETQ / "ampliacion" / "etiquetas_ampliacion.csv", encoding="utf-8")):
        fecha = datetime.fromisoformat(r["publicado_utc"]).astimezone(CL).date().isoformat()
        rel, sen = int(r["relevante"]), int(r["sentimiento"])
        y = 0 if rel == 0 else {-1: 1, 0: 2, 1: 3}[sen]
        out.append({"id": f"{r['lote']}_{r['ticker']}_{norm(r['titulo'])[:40]}", "id_original": None,
                    "ticker": r["ticker"], "empresa": r["empresa"], "titulo": r["titulo"],
                    "fecha": fecha, "y": y, "origen": "ampliacion"})
    return out


def cargar(solo_originales=False):
    filas = originales_v21() + ([] if solo_originales else ampliacion())
    for f in filas:
        f["x"] = f"{f['empresa']}: {f['titulo']}"
        f["clave"] = (f["ticker"], norm(f["titulo"]))
    test = [f for f in filas if f["fecha"] >= CORTE_TEST]
    en_test = {f["clave"] for f in test}
    val = [f for f in filas if CORTE_VAL <= f["fecha"] < CORTE_TEST and f["clave"] not in en_test]
    en_val = {f["clave"] for f in val}
    train = [f for f in filas if f["fecha"] < CORTE_VAL and f["clave"] not in en_test | en_val]
    return train, val, test


if __name__ == "__main__":
    import collections
    tr, va, te = cargar()
    tot = len(tr) + len(va) + len(te)
    for n, s in [("entrenamiento", tr), ("validación", va), ("prueba", te)]:
        c = collections.Counter(f["y"] for f in s)
        print(f"{n:14} {len(s):6} ({len(s) / tot:.0%})  " + " · ".join(f"{CLASES[k]} {c[k]}" for k in range(4)))
