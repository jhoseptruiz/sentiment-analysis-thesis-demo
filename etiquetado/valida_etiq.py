"""Valida un .etiq contra su .txt sin escribir nada:  python valida_etiq.py ruta/lote_NN.etiq"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lotes_ampliacion import leer_etiq
e = Path(sys.argv[1]); t = e.with_suffix(".txt")
n = sum(1 for _ in open(t, encoding="utf-8"))
c = leer_etiq(e, n)
faltan = [i for i, x in enumerate(c) if x is None]
print(f"{e.name}: {n} titulares · " + (f"FALTAN {len(faltan)} (primeras: {faltan[:10]})" if faltan else "OK, completo"))
sys.exit(1 if faltan else 0)
