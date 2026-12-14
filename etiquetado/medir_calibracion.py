"""Acuerdo de cada anotador (calib_X.etiq) con la clave de Claude principal, en 4 clases y en señal."""
import sys
from pathlib import Path
import numpy as np
from sklearn.metrics import cohen_kappa_score, f1_score
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lotes_ampliacion import leer_etiq
C = Path(__file__).resolve().parent / "ampliacion" / "calibracion"
clave = leer_etiq(Path(sys.argv[1]), 60)
m4 = {"x": 0, "-": 1, "0": 2, "+": 3}; ms = {"x": 0, "-": -1, "0": 0, "+": 1}
y = np.array([m4[c] for c in clave]); ys = np.array([ms[c] for c in clave])
txt = open(C / "calibracion.txt", encoding="utf-8").read().splitlines()
for p in sorted(C.glob("calib_*.etiq")):
    try:
        a = leer_etiq(p, 60)
    except Exception as e:
        print(p.name, "error:", e); continue
    if None in a:
        print(p.name, "incompleto"); continue
    pa = np.array([m4[c] for c in a]); ps = np.array([ms[c] for c in a])
    print(f"{p.stem}: acuerdo {np.mean(pa == y):.0%} · 4 clases F1 {f1_score(y, pa, average='macro', labels=[0,1,2,3]):.3f} "
          f"kappa {cohen_kappa_score(y, pa):.3f} · señal kappa {cohen_kappa_score(ys, ps):.3f}")
    for j in np.where(pa != y)[0]:
        print(f"     {j:2} yo {clave[j]} · {p.stem[-1]} {a[j]} | {txt[j].split('|', 1)[1][:90]}")
