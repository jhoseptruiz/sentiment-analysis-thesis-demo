"""Estudio de eventos: después de cierto tipo de noticia, ¿cuánto se movió la acción en promedio
a 1, 5, 20 y 60 días hábiles? Retorno anormal acumulado (acción − promedio de las 10 acciones)."""
from pathlib import Path

import numpy as np
import pandas as pd

P = pd.read_csv(Path(__file__).resolve().parent.parent / "pruebas_senal/resultados_2026-11-21_0234/panel.csv",
                encoding="utf-8-sig", parse_dates=["sesion"])[["sesion", "ticker", "ret0"]].dropna()
P["abn"] = P.ret0 - P.groupby("sesion").ret0.transform("mean")
P = P.sort_values(["ticker", "sesion"]).reset_index(drop=True)
P["pos"] = P.groupby("ticker").cumcount()
HOR = [1, 5, 20, 60]


def car(ticker, sesion, h):
    """Retorno anormal acumulado desde el día de la noticia (incluido) hasta h días hábiles."""
    s = P[P.ticker == ticker]
    i = s.index[s.sesion >= sesion]
    if len(i) == 0:
        return np.nan
    i0 = i[0]
    fin = i0 + h - 1
    if fin > s.index[-1]:
        return np.nan
    return P.loc[i0:fin, "abn"].sum()


def detalle_copec():
    print("## Copec: cargos de la SMA por excesos en Quintero (14 y 16-10-2026)\n")
    s = P[P.ticker == "COPEC.SN"].set_index("sesion")
    for f in ["2026-10-14", "2026-10-16"]:
        fila = [f"{h} días: {car('COPEC.SN', pd.Timestamp(f), h):+.1%}" for h in [1, 5, 20]]
        print(f"  desde {f}: " + " · ".join(fila))
    ult = s.index.max()
    print(f"  (datos de precio hasta {ult.date()}; 60 días todavía no se cumplen)\n")


TIPOS = {
    "Resultados con alza": r"(utilidad|ganancia|beneficio|ebitda).*(sube|crece|alza|aument|eleva|triplica|salta|\d+ ?%)",
    "Resultados con caída": r"(utilidad|ganancia|beneficio|resultado).*(cae|ca[ií]da|baja|retrocede|pierde|p[eé]rdida)",
    "Sanciones, cargos, multas": r"\bSMA\b|cargos|multa|sanci[oó]n|sumario|formula",
    "Juicios y fallos": r"corte suprema|tribunal|demanda|fallo|juicio",
    "Inversiones y expansión": r"invertir[aá]|inversi[oó]n(es)? (de|por)|expansi[oó]n|abrir[aá]|nueva planta|proyecto",
    "Ventas de activos": r"\bvende\b|venta de|concreta venta|adquiere (los )?activos",
    "Compras y adquisiciones": r"adquiri|adquisici|compra (de|a)|suma otra marca|interesad",
    "Cambios de gerente o directorio": r"gerente general|director(io)?|renuncia|nombra|designa|nuevo ceo|presidente",
}


def por_tipo():
    C = pd.read_csv("../etiquetado/etiquetas_claude.csv", parse_dates=["sesion"])
    C = C[C.relevante == 1]
    filas = []
    for tipo, rx in TIPOS.items():
        ev = C[C.titulo.str.contains(rx, case=False, regex=True)][["ticker", "sesion"]].drop_duplicates()
        fila = {"Tipo": tipo, "Eventos": len(ev)}
        for h in HOR:
            v = np.array([car(t, s, h) for t, s in zip(ev.ticker, ev.sesion)])
            v = v[~np.isnan(v)]
            if len(v) < 5:
                fila[f"{h}d"] = "—"
                continue
            ic = 1.96 * v.std(ddof=1) / np.sqrt(len(v))
            sig = "*" if abs(v.mean()) > ic else ""
            fila[f"{h}d"] = f"{v.mean():+.1%}{sig} ({(v > 0).mean():.0%}↑, n={len(v)})"
        filas.append(fila)
    print("## Retorno anormal acumulado promedio por tipo de noticia (relevantes según mis etiquetas)")
    print("   * = el promedio se aleja de 0 más que su margen de error al 95%\n")
    print(pd.DataFrame(filas).to_string(index=False))


if __name__ == "__main__":
    detalle_copec()
    por_tipo()
