"""Prueba realista de la señal (Ec. 1.1) con el sentimiento fuera de muestra de BETO+FinancES v2.

Señal = w·Sentimiento + (1−w)·Indicador, ambos en [−1, 1].
- Sentimiento: predicciones fuera de muestra (predicciones_oof.csv; ventana expansiva, nada del futuro).
  Como referencia "oráculo", lo mismo con las etiquetas de Claude.
- Precios: Yahoo (31 emisores del MSCI IPSA). Mercado: promedio de igual peso de los otros 30 (el ETF IPSA
  CFMITNIPSA.SN es ilíquido). Retorno anormal = acción − mercado.
- Una noticia publicada después del cierre (16:00, Santiago) cuenta para la sesión siguiente.
- Titulares casi iguales del mismo emisor en 48 h = un evento (un voto).
- Periodo: 2025-01 → 2026-11. Los pesos se eligen con 2025 y se evalúan en 2026.

Esto mide valor informativo, no propone un modelo de pronóstico (ver marco normativo del informe).
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(Path.home() / "pruebas_senal"))
sys.path.insert(0, str(AQUI))
import pruebas_senal as PS  # noqa: E402
from recolectar_noticias import EMISORES  # noqa: E402

MERCADO = "CFMITNIPSA.SN"
VENTANA = 3
INICIO, CORTE_SEL = "2025-01-01", "2026-01-01"
LIMPIO = "--limpio" in sys.argv
SIG = np.array([0, -1, 0, 1])
BOLSA = (r"\bbolsa\b|\bipsa\b|\bacci[oó]n(es)?\b|\bpapeles?\b|\bse dispara|\bse desploma|\blidera(n)? (las )?(alzas|bajas|ca[ií]das)"
         r"|\bwall street\b|\bburs[aá]til")


# ------------------------------------------------------------------ datos
def precios():
    cache = AQUI / "precios_v2.pkl"
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    import yfinance as yf
    datos = {}
    for tk in [t.replace("?", "") for t in EMISORES] + [MERCADO]:
        df = yf.download(tk, period="4y", interval="1d", auto_adjust=True, progress=False, threads=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[["Close", "Volume"]].dropna()
        df = df[df["Close"] > 0]
        df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
        datos[tk] = df
    cache.write_bytes(pickle.dumps(datos))
    return datos


def noticias():
    n = pd.read_csv(next((a for a in sys.argv[1:] if not a.startswith("--")), AQUI / "predicciones_oof.csv"))
    n["ticker"] = n["ticker"].str.replace("?", "", regex=False)
    n["publicado_utc"] = pd.to_datetime(n["publicado_utc"], utc=True, format="mixed")
    P = n[["p_norel", "p_neg", "p_neu", "p_pos"]].to_numpy()
    n["clase_modelo"] = P.argmax(1)
    n["s_modelo"] = SIG[n["clase_modelo"]]                     # −1/0/+1 (no relevante = 0)
    n["rel_modelo"] = (n["clase_modelo"] != 0).astype(int)
    n["prob_modelo"] = n["p_pos"] - n["p_neg"]                  # continuo en [−1, 1]
    n["s_claude"] = SIG[n["y_claude"]]
    n["rel_claude"] = (n["y_claude"] != 0).astype(int)
    # titulares que solo describen el movimiento en bolsa (tautológicos con el retorno del día): control de robustez
    n["bolsa"] = n["titulo"].str.contains(BOLSA, case=False, regex=True).astype(int)
    return n


# ------------------------------------------------------------------ armado del panel
def panel(P, N):
    # mercado = promedio de igual peso de los OTROS emisores (el ETF IPSA es ilíquido: 76 de 224 días sin transar en 2026)
    C = pd.DataFrame({tk: df["Close"] for tk, df in P.items() if tk != MERCADO}).sort_index()
    R = C.pct_change()
    F = {h: C.shift(-h) / C - 1 for h in (1, 5)}
    def loo(M, tk):
        n = M.notna().sum(1) - M[tk].notna()
        return (M.sum(1) - M[tk].fillna(0)) / n.clip(lower=1)
    filas = []
    for tk, df in P.items():
        if tk == MERCADO:
            continue
        ind = PS.indicadores(df)
        ind["ar0"] = ind["ret0"] - loo(R, tk).reindex(df.index)
        for h in (1, 5):
            ind[f"far{h}"] = ind[f"fwd{h}"] - loo(F[h], tk).reindex(df.index)
        ind["mom20"] = np.tanh((df["Close"] / df["Close"].shift(20) - 1) / (ind["ret0"].rolling(250, min_periods=60).std() * np.sqrt(20)))
        ses = df.index
        nt = N[N["ticker"] == tk].copy()
        if len(nt):
            nt["sesion"] = PS.asignar_sesion(nt, ses)
            nt = nt.dropna(subset=["sesion"])
            nt = PS.agrupar_eventos(nt.rename(columns={"titulo": "titulo"}))
            ev = nt.groupby("evento").agg(sesion=("sesion", "first"), s_modelo=("s_modelo", "mean"),
                                          rel_modelo=("rel_modelo", "max"), prob_modelo=("prob_modelo", "mean"),
                                          relw=("p_norel", lambda x: float(np.mean(1 - x))),
                                          s_claude=("s_claude", "mean"), rel_claude=("rel_claude", "max"),
                                          bolsa=("bolsa", "max"))
            ev["s_modelo_nb"] = ev["s_modelo"]; ev["rel_modelo_nb"] = ev["rel_modelo"] * (1 - ev["bolsa"])
        else:
            ev = pd.DataFrame(columns=["sesion"])
        dia = pd.DataFrame(index=ses)
        for fuente in ("modelo", "claude", "modelo_nb"):
            e = ev[ev[f"rel_{fuente}"] == 1] if len(ev) else ev
            g = e.groupby("sesion")[f"s_{fuente}"] if len(e) else None
            suma = g.sum().reindex(ses).fillna(0) if g is not None else pd.Series(0.0, index=ses)
            cuenta = g.count().reindex(ses).fillna(0) if g is not None else pd.Series(0.0, index=ses)
            dia[f"Sdia_{fuente}"] = np.where(cuenta > 0, suma / cuenta.clip(lower=1), np.nan)
            sv, cv = suma.rolling(VENTANA, min_periods=1).sum(), cuenta.rolling(VENTANA, min_periods=1).sum()
            dia[f"Sprom_{fuente}"] = np.where(cv > 0, sv / cv.clip(lower=1), 0.0)       # promedio simple (propuesta)
            dia[f"Sneto_{fuente}"] = np.tanh(sv / 2)                                      # cuenta el número de noticias
            dia[f"n_{fuente}"] = cv
        if len(ev):
            gp = ev.groupby("sesion")
            num = (ev["prob_modelo"] * ev["relw"]).groupby(ev["sesion"]).sum().reindex(ses).fillna(0)
            den = gp["relw"].sum().reindex(ses).fillna(0)
            dia["Sprob_modelo"] = np.where(den.rolling(VENTANA, min_periods=1).sum() > 0.5,
                                           num.rolling(VENTANA, min_periods=1).sum() / den.rolling(VENTANA, min_periods=1).sum().clip(lower=1e-9), 0.0)
        else:
            dia["Sprob_modelo"] = 0.0
        x = pd.concat([ind, dia], axis=1)
        x["ticker"] = tk
        filas.append(x)
    pan = pd.concat(filas)
    pan.index.name = "fecha"
    return pan.reset_index()


# ------------------------------------------------------------------ métricas
def ic_diario(pan, col, obj):
    """Coeficiente de información: correlación de rangos entre emisores cada día; media y t.
    Para horizontes de h días se usan solo fechas separadas por h sesiones (sin traslape), para que t sea honesto."""
    h = int(obj[-1]) if obj.startswith("far") else 1
    fechas = np.sort(pan["fecha"].unique())[::h]
    d = pan[pan["fecha"].isin(fechas)][["fecha", col, obj]].dropna()
    v = []
    for _, g in d.groupby("fecha"):
        if len(g) >= 8 and g[col].nunique() > 2:
            c = g[col].rank().corr(g[obj].rank())
            if np.isfinite(c):
                v.append(c)
    v = np.array(v)
    if len(v) < 10:
        return np.nan, np.nan, len(v)
    return v.mean(), v.mean() / v.std(ddof=1) * np.sqrt(len(v)), len(v)


def estudio_eventos(pan, col):
    """Retorno anormal medio el día de la noticia (y día previo y siguiente) según la clase del día."""
    d = pan.dropna(subset=[col, "ar0"]).copy()
    d["clase"] = np.sign(d[col])
    d["ar_m1"] = d.groupby("ticker")["ar0"].shift(1)
    d["ar_p1"] = d.groupby("ticker")["ar0"].shift(-1)
    out = {}
    for c, nombre in ((-1, "neg"), (0, "neu"), (1, "pos")):
        g = d[d["clase"] == c]
        out[nombre] = (len(g), g["ar_m1"].mean() * 1e4, g["ar0"].mean() * 1e4, g["ar_p1"].mean() * 1e4,
                       g["ar0"].std() / np.sqrt(max(len(g), 1)) * 1e4)
    pos, neg = d[d["clase"] == 1]["ar0"], d[d["clase"] == -1]["ar0"]
    t = (pos.mean() - neg.mean()) / np.sqrt(pos.var() / len(pos) + neg.var() / len(neg))
    nz = d[(d["clase"] != 0) & (d["ar0"] != 0)]
    conc = float((np.sign(nz["ar0"]) == nz["clase"]).mean())
    return out, (pos.mean() - neg.mean()) * 1e4, t, conc, len(nz)


def estabilidad(pan, col):
    return PS.cambios_signo_mes(pan, col), 100 * float((pan[col].abs() < 0.1).mean())


# ------------------------------------------------------------------ principal
def main():
    P = precios()
    N = noticias()
    pan = panel(P, N)
    pan = pan[pan["fecha"] >= INICIO]
    nota = ""
    if LIMPIO:
        # Yahoo congeló los cierres de casi todos los emisores .SN en jul-oct 2026 (precio repetido).
        # Se excluyen esas sesiones, las 5 previas (sus retornos a 5 días entran al tramo) y la primera posterior (salto acumulado).
        C = pd.DataFrame({tk: df["Close"] for tk, df in P.items() if tk != MERCADO}).sort_index()
        fz = (C.diff() == 0).mean(axis=1) > 0.5
        malas = set()
        idx = list(C.index)
        for i, d in enumerate(idx):
            if fz.iloc[i]:
                malas.update(idx[max(0, i - 5): min(len(idx), i + 2)])
        n0 = len(pan)
        pan = pan[~pan["fecha"].isin(malas)]
        nota = (f"**Versión limpia:** se excluyen {int(fz[fz.index >= INICIO].sum())} sesiones con precios congelados en Yahoo "
                f"(más de la mitad de los emisores con cierre repetido), las 5 previas y la siguiente: {n0 - len(pan)} emisor-días fuera.\n")
    sel, eva = pan[pan["fecha"] < CORTE_SEL], pan[pan["fecha"] >= CORTE_SEL]
    L = [f"# Prueba realista de la señal v2\n\nPeriodo {pan['fecha'].min():%Y-%m-%d} → {pan['fecha'].max():%Y-%m-%d} · "
         f"{pan['ticker'].nunique()} emisores · {len(pan)} emisor-días · noticias fuera de muestra: {len(N)}\n", nota]

    L.append("## 1. ¿El sentimiento coincide con lo que hizo el mercado? (estudio de eventos, días con noticias)\n")
    L.append("Retorno anormal medio (acción − promedio de los otros 30 emisores) en puntos base. t = diferencia pos − neg.\n")
    L.append("| Fuente | Clase | Días | AR día −1 | **AR día 0** | AR día +1 |\n|---|---|---|---|---|---|")
    resumen = []
    for col, nom in (("Sdia_modelo", "Modelo (fuera de muestra)"), ("Sdia_claude", "Etiquetas Claude (oráculo)"),
                     ("Sdia_modelo_nb", "Modelo, sin titulares de bolsa")):
        ev, dif, t, conc, n = estudio_eventos(pan, col)
        for k in ("neg", "neu", "pos"):
            c = ev[k]
            L.append(f"| {nom} | {k} | {c[0]} | {c[1]:+.1f} | **{c[2]:+.1f}** ± {c[4]:.1f} | {c[3]:+.1f} |")
        resumen.append(f"- {nom}: diferencia pos − neg el día 0 = **{dif:+.1f} pb** (t = {t:.2f}); "
                       f"concordancia de signo con el retorno anormal = {conc:.1%} (n = {n})")
    L += [""] + resumen + [""]

    L.append("## 2. Valor informativo hacia adelante (coeficiente de información diario, entre emisores)\n")
    L.append("IC = correlación de rangos entre la señal al cierre de t y el retorno anormal siguiente (5 días: sin traslape). t > 2 ≈ significativo.\n")
    series = ["Sprom_modelo", "Sneto_modelo", "Sprob_modelo", "Sprom_claude",
              "cruce_cont", "rsi_reversion", "rsi_inercia", "macd_norm", "mom20"]
    L.append("| Serie | IC 1 día (t) | IC 5 días (t) | Cambios de signo/mes | % cerca de 0 |\n|---|---|---|---|---|")
    for s in series:
        a = ic_diario(pan, s, "far1"); b = ic_diario(pan, s, "far5"); st = estabilidad(pan, s)
        L.append(f"| {s} | {a[0]:+.3f} ({a[1]:+.1f}) | {b[0]:+.3f} ({b[1]:+.1f}) | {st[0]:.2f} | {st[1]:.0f}% |")
    L.append("")

    L.append("## 3. Fórmula: Señal = w·S + (1−w)·I  (w elegido en 2025, evaluado en 2026)\n")
    L.append("| S | I | w | IC 5d 2025 (t) | **IC 5d 2026 (t)** | IC 1d 2026 (t) | Cambios/mes |\n|---|---|---|---|---|---|---|")
    mejores = []
    for S in ("Sprom_modelo", "Sprob_modelo", "Sneto_modelo"):
        for I in ("cruce_cont", "rsi_reversion", "mom20"):
            res = []
            for w in (0, 0.25, 0.5, 0.75, 1):
                for d in (sel, eva, pan):
                    d[f"_s"] = w * d[S].fillna(0) + (1 - w) * d[I]
                a, b, c = ic_diario(sel, "_s", "far5"), ic_diario(eva, "_s", "far5"), ic_diario(eva, "_s", "far1")
                res.append((w, a, b, c, estabilidad(pan, "_s")[0]))
            wbest = max(res, key=lambda r: -9 if np.isnan(r[1][0]) else r[1][0])
            for w, a, b, c, cs in res:
                marca = " ←" if w == wbest[0] else ""
                L.append(f"| {S} | {I} | {w}{marca} | {a[0]:+.3f} ({a[1]:+.1f}) | **{b[0]:+.3f} ({b[1]:+.1f})** | {c[0]:+.3f} ({c[1]:+.1f}) | {cs:.2f} |")
            mejores.append((S, I, wbest))
    L.append("\n← = peso elegido con 2025.\n")
    (AQUI / ("resultados_senal_v2_limpio.md" if LIMPIO else "resultados_senal_v2.md")).write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
