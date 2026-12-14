#!/usr/bin/env python3
"""
Pruebas de diseño de la señal (Ecuación 1.1) - Anteproyecto de Título.

Objetivo: ayudar a decidir, con datos reales del mercado chileno,
  1) cómo llevar cada indicador técnico a la escala [-1, 1],
  2) si el sentimiento de la ventana se promedia simple o ponderado por la confianza,
  3) qué pesos w1/w2 usar por defecto (solo como referencia, NO para optimizarlos).

No es la validación del Proyecto de Título (event study): el modelo de sentimiento
no está afinado con noticias financieras y la muestra de noticias es acotada.

Uso (en Windows, desde la carpeta del script):
    pip install yfinance feedparser transformers torch pandas numpy tzdata
    python pruebas_senal.py                 # prueba completa (requiere internet)
    python pruebas_senal.py --meses 6       # menos historial de noticias (más rápido)
    python pruebas_senal.py --mistral 60    # además compara BETO con Mistral (Ollama) en 60 titulares
    python pruebas_senal.py --demo          # datos simulados, sin internet (solo verifica que corre)

Salida: carpeta resultados_AAAA-MM-DD_HHMM/ con resultados.md, noticias.csv y panel.csv.
Sube resultados.md (y si puedes noticias.csv) al chat.
"""
import argparse
import json
import math
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ---------------------------------------------------------------- configuración
ACTIVOS = {
    # ticker Yahoo: (nombre, búsqueda en Google News, alias para vincular el titular)
    "SQM-B.SN":      ("SQM",              '"SQM"',              ["sqm", "soquimich"]),
    "CHILE.SN":      ("Banco de Chile",   '"Banco de Chile"',   ["banco de chile", "bchile"]),
    "FALABELLA.SN":  ("Falabella",        '"Falabella"',        ["falabella"]),
    "COPEC.SN":      ("Empresas Copec",   '"Copec"',            ["copec"]),
    "ENELCHILE.SN":  ("Enel Chile",       '"Enel Chile"',       ["enel chile", "enel"]),
    "LTM.SN":        ("Latam Airlines",   '"Latam Airlines"',   ["latam"]),
    "CENCOSUD.SN":   ("Cencosud",         '"Cencosud"',         ["cencosud"]),
    "CMPC.SN":       ("CMPC",             '"CMPC"',             ["cmpc"]),
    "BSANTANDER.SN": ("Santander Chile",  '"Santander Chile"',  ["santander"]),
    "CCU.SN":        ("CCU",              '"CCU"',              ["ccu"]),
}
ZONA = "America/Santiago"
CIERRE = (16, 0)          # cierre de la sesión continua de la Bolsa de Santiago (verificar)
VENTANA = 3               # días hábiles de la ventana de sentimiento (RF-21)
HORIZONTES = (1, 5)       # días hábiles hacia adelante para evaluar
PESOS = [(0.5, 0.5), (0.3, 0.7), (0.7, 0.3)]
MODELO_BETO = "finiteautomata/beto-sentiment-analysis"   # BETO afinado con tuits (TASS)
MODELO_MISTRAL = "mistral:instruct"
URL_OLLAMA = "http://localhost:11434/api/generate"


def log(msg):
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


# ---------------------------------------------------------------- precios
def descargar_precios(anios):
    import yfinance as yf
    datos = {}
    for tk in ACTIVOS:
        try:
            df = yf.download(tk, period=f"{anios}y", interval="1d", auto_adjust=True,
                             progress=False, threads=False)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df[["Close", "Volume"]].dropna()
            df = df[df["Close"] > 0]
            if len(df) < 120:
                log(f"  {tk}: solo {len(df)} jornadas, se omite")
                continue
            df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
            datos[tk] = df
            log(f"  {tk}: {len(df)} jornadas ({df.index[0]:%Y-%m-%d} a {df.index[-1]:%Y-%m-%d})")
        except Exception as e:
            log(f"  {tk}: error al descargar ({e})")
    return datos


def precios_demo(anios, semilla=7):
    rng = np.random.default_rng(semilla)
    fechas = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=int(252 * anios))
    datos = {}
    for tk in ACTIVOS:
        r = rng.normal(0.0002, 0.018, len(fechas))
        for i in range(1, len(r)):            # algo de inercia para que haya señal que medir
            r[i] += 0.05 * r[i - 1]
        close = 1000 * np.exp(np.cumsum(r))
        vol = np.exp(rng.normal(13, 0.5, len(fechas)) + 8 * np.abs(r))
        datos[tk] = pd.DataFrame({"Close": close, "Volume": vol}, index=fechas)
    return datos


# ---------------------------------------------------------------- indicadores (solo pasado)
def rsi_wilder(close, n=14):
    d = close.diff()
    sube = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    baja = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    rs = sube / baja.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def indicadores(df):
    c, v = df["Close"], df["Volume"]
    out = pd.DataFrame(index=df.index)
    out["ret0"] = c.pct_change()
    for h in HORIZONTES:
        out[f"fwd{h}"] = c.shift(-h) / c - 1          # solo para evaluar, nunca entra a la señal
    # cruce de medias 20/50
    gap = c.rolling(20).mean() / c.rolling(50).mean() - 1
    out["cruce_bin"] = np.sign(gap)
    out["cruce_cont"] = np.tanh(gap / gap.rolling(250, min_periods=60).std())
    # RSI 14
    rsi = rsi_wilder(c)
    out["rsi_inercia"] = (rsi - 50) / 50              # RSI alto = sesgo al alza
    out["rsi_reversion"] = (50 - rsi) / 50            # RSI alto = sobrecompra = sesgo a la baja
    # MACD 12/26/9
    macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    hist = macd - macd.ewm(span=9, adjust=False).mean()
    out["macd_norm"] = np.tanh(hist / hist.rolling(250, min_periods=60).std())
    # volumen anómalo: z del log-volumen frente a los 60 días previos, con el signo del día
    lv = np.log(v + 1)
    z = (lv - lv.rolling(60).mean().shift(1)) / lv.rolling(60).std().shift(1)
    out["volumen_anomalo"] = np.sign(out["ret0"]) * np.tanh(z.clip(lower=0) / 2)
    return out


CANDIDATOS_IND = ["cruce_bin", "cruce_cont", "rsi_inercia", "rsi_reversion", "macd_norm", "volumen_anomalo"]


# ---------------------------------------------------------------- noticias
def _sin_tildes(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def _contiene_alias(titulo, alias):
    t = " " + re.sub(r"[^a-z0-9 ]", " ", _sin_tildes(titulo)) + " "
    return any(f" {a} " in t for a in alias)


def descargar_noticias(meses):
    import feedparser
    filas, vistos = [], set()
    hoy = datetime.now(timezone.utc).date()
    for tk, (nombre, consulta, alias) in ACTIVOS.items():
        n_tk = 0
        for m in range(meses):
            hasta = hoy - timedelta(days=30 * m)
            desde = hoy - timedelta(days=30 * (m + 1))
            q = f"{consulta} after:{desde:%Y-%m-%d} before:{hasta:%Y-%m-%d}"
            url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(q)
                   + "&hl=es-419&gl=CL&ceid=CL:es-419")
            for intento in range(3):
                try:
                    feed = feedparser.parse(url, agent="Mozilla/5.0")
                    break
                except Exception:
                    time.sleep(5)
            else:
                continue
            for e in feed.entries:
                if not getattr(e, "published_parsed", None):
                    continue            # sin fecha y hora no se usa (integridad temporal)
                medio = e.get("source", {}).get("title", "") if isinstance(e.get("source"), dict) else ""
                titulo = e.title
                if medio and titulo.endswith(" - " + medio):
                    titulo = titulo[: -len(medio) - 3]
                pub = datetime(*e.published_parsed[:6], tzinfo=timezone.utc)
                clave = (_sin_tildes(titulo), tk)
                if clave in vistos:
                    continue
                vistos.add(clave)
                filas.append({"ticker": tk, "titulo": titulo.strip(), "medio": medio,
                              "publicado_utc": pub, "url": e.link})
                n_tk += 1
            time.sleep(1.2)
        log(f"  {tk}: {n_tk} titulares")
    df = pd.DataFrame(filas)
    if df.empty:
        return df
    # vinculación por diccionario de alias (RF-20): se descartan titulares que no nombran a la empresa
    df["vinculado"] = [_contiene_alias(t, ACTIVOS[tk][2]) for t, tk in zip(df["titulo"], df["ticker"])]
    return df


def noticias_demo(precios, semilla=11):
    rng = np.random.default_rng(semilla)
    filas = []
    for tk, df in precios.items():
        ret = df["Close"].pct_change()
        fechas = df.index[-260:]
        for d in fechas:
            for _ in range(rng.poisson(0.6)):
                hora = rng.integers(0, 24)
                pub = (pd.Timestamp(d) + pd.Timedelta(hours=int(hora))).tz_localize(ZONA).tz_convert("UTC")
                r = ret.get(d, 0) or 0
                filas.append({"ticker": tk, "titulo": f"{ACTIVOS[tk][0]} noticia simulada {len(filas)}",
                              "medio": "Demo", "publicado_utc": pub.to_pydatetime(), "url": f"demo://{len(filas)}",
                              "vinculado": True, "_r": r})
    return pd.DataFrame(filas)


# ---------------------------------------------------------------- clasificación
def clasificar_beto(titulos):
    from transformers import pipeline
    import torch
    disp = 0 if torch.cuda.is_available() else -1
    log(f"  modelo {MODELO_BETO} en {'GPU' if disp == 0 else 'CPU'}")
    clf = pipeline("text-classification", model=MODELO_BETO, device=disp, truncation=True)
    mapa = {"POS": 1, "NEG": -1, "NEU": 0}
    etiquetas, confianzas = [], []
    t0 = time.time()
    for i in range(0, len(titulos), 32):
        for r in clf(titulos[i:i + 32]):
            etiquetas.append(mapa.get(r["label"].upper()[:3], 0))
            confianzas.append(float(r["score"]))
    log(f"  {len(titulos)} titulares en {time.time() - t0:.1f} s")
    return etiquetas, confianzas


def clasificar_demo(df, semilla=3):
    rng = np.random.default_rng(semilla)
    et, cf = [], []
    for r in df["_r"]:
        p = 0.5 + np.clip(r * 15, -0.3, 0.3)        # el sentimiento simulado se correlaciona con el retorno
        u = rng.random()
        et.append(1 if u < p * 0.6 else (-1 if u > 1 - (1 - p) * 0.6 else 0))
        cf.append(float(rng.uniform(0.4, 0.99)))
    return et, cf


def clasificar_mistral(titulos):
    etiquetas = []
    for t in titulos:
        prompt = ("Clasifica el sentimiento financiero del siguiente titular de prensa chilena para la "
                  "empresa que menciona. Responde solo con una palabra: positivo, negativo o neutro.\n"
                  f"Titular: {t}\nRespuesta:")
        body = json.dumps({"model": MODELO_MISTRAL, "prompt": prompt, "stream": False,
                           "options": {"temperature": 0}}).encode()
        try:
            req = urllib.request.Request(URL_OLLAMA, data=body, headers={"Content-Type": "application/json"})
            resp = json.loads(urllib.request.urlopen(req, timeout=120).read())["response"].lower()
            etiquetas.append(1 if "posit" in resp else (-1 if "negat" in resp else 0))
        except Exception as e:
            log(f"  Mistral no respondió ({e}); se detiene la comparación")
            break
    return etiquetas


# ---------------------------------------------------------------- agrupación en eventos y sesiones
def agrupar_eventos(df, umbral=0.5, horas=48):
    """Titulares del mismo activo con >= 50% de palabras en común dentro de 48 h = un evento (RF-18)."""
    df = df.sort_values(["ticker", "publicado_utc"]).reset_index(drop=True)
    ev = np.zeros(len(df), dtype=int)
    sig = 0
    for tk, g in df.groupby("ticker", sort=False):
        recientes = []
        for i, fila in g.iterrows():
            pal = set(w for w in re.sub(r"[^a-z0-9 ]", " ", _sin_tildes(fila["titulo"])).split() if len(w) > 3)
            asignado = None
            for (t_ev, pal_ev, id_ev) in recientes:
                if (fila["publicado_utc"] - t_ev).total_seconds() <= horas * 3600 and pal and pal_ev:
                    if len(pal & pal_ev) / len(pal | pal_ev) >= umbral:
                        asignado = id_ev
                        break
            if asignado is None:
                sig += 1
                asignado = sig
                recientes.append((fila["publicado_utc"], pal, asignado))
            ev[i] = asignado
    df["evento"] = ev
    return df


def asignar_sesion(df_not, sesiones):
    """Primera sesión cuyo cierre es posterior a la publicación (RF-21)."""
    cierres = (pd.DatetimeIndex(sesiones) + pd.Timedelta(hours=CIERRE[0], minutes=CIERRE[1])).tz_localize(ZONA)
    pub = pd.to_datetime(df_not["publicado_utc"], utc=True).dt.tz_convert(ZONA)
    idx = cierres.searchsorted(pub, side="right")
    validos = idx < len(sesiones)
    out = pd.Series(pd.NaT, index=df_not.index, dtype="datetime64[ns]")
    out[validos] = pd.DatetimeIndex(sesiones)[idx[validos]]
    return out


def sentimiento_por_sesion(not_tk, sesiones):
    """Por sesión: S_prom (promedio simple) y S_pond (ponderado por confianza) en la ventana, y S_dia."""
    ev = (not_tk.sort_values("confianza", ascending=False)
                .groupby("evento").first()[["sesion", "etiqueta", "confianza"]])   # un voto por evento
    ev = ev.dropna(subset=["sesion"])
    pos = {d: i for i, d in enumerate(sesiones)}
    n = len(sesiones)
    suma, suma_pond, peso, cuenta = (np.zeros(n) for _ in range(4))
    for _, r in ev.iterrows():
        i = pos.get(pd.Timestamp(r["sesion"]))
        if i is None:
            continue
        suma[i] += r["etiqueta"]
        suma_pond[i] += r["etiqueta"] * r["confianza"]
        peso[i] += r["confianza"]
        cuenta[i] += 1
    def ventana(x):
        return pd.Series(x).rolling(VENTANA, min_periods=1).sum().to_numpy()
    s_c, s_s, s_p, s_w = ventana(cuenta), ventana(suma), ventana(suma_pond), ventana(peso)
    res = pd.DataFrame(index=pd.DatetimeIndex(sesiones))
    res["eventos_ventana"] = s_c
    res["S_prom"] = np.where(s_c > 0, s_s / np.maximum(s_c, 1), 0.0)          # sin noticias = 0
    res["S_pond"] = np.where(s_w > 0, s_p / np.maximum(s_w, 1e-9), 0.0)
    res["S_dia"] = np.where(cuenta > 0, suma / np.maximum(cuenta, 1), np.nan)  # solo noticias de esa sesión
    return res


# ---------------------------------------------------------------- métricas
def spearman(a, b):
    m = a.notna() & b.notna()
    if m.sum() < 30:
        return np.nan
    return float(np.corrcoef(a[m].rank(), b[m].rank())[0, 1])


def acierto(x, y):
    m = x.notna() & y.notna() & (x != 0) & (y != 0)
    n = int(m.sum())
    if n < 30:
        return np.nan, n
    return float((np.sign(x[m]) == np.sign(y[m])).mean()), n


def cambios_signo_mes(panel, col):
    tasas = []
    for _, g in panel.groupby("ticker"):
        s = np.sign(g[col].dropna())
        s = s[s != 0]
        if len(s) < 40:
            continue
        meses = len(s) / 21
        tasas.append((s != s.shift()).iloc[1:].sum() / meses)
    return float(np.mean(tasas)) if tasas else np.nan


def fila_metricas(panel, col):
    f = {"serie": col}
    for h in HORIZONTES:
        a, n = acierto(panel[col], panel[f"fwd{h}"])
        f[f"acierto_{h}d"] = a
        f[f"n_{h}d"] = n
        f[f"spearman_{h}d"] = spearman(panel[col], panel[f"fwd{h}"])
    x = panel[col].dropna()
    f["saturado_%"] = 100 * float((x.abs() > 0.9).mean()) if len(x) else np.nan
    f["cerca_de_0_%"] = 100 * float((x.abs() < 0.1).mean()) if len(x) else np.nan
    f["cambios_signo_mes"] = cambios_signo_mes(panel, col)
    return f


def fmt(v, p=3):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "-"
    if isinstance(v, (int, np.integer)):
        return str(v)
    return f"{v:.{p}f}"


def tabla_md(filas, cols, titulos=None):
    titulos = titulos or cols
    out = ["| " + " | ".join(titulos) + " |", "|" + "---|" * len(cols)]
    for f in filas:
        out.append("| " + " | ".join(fmt(f.get(c)) if not isinstance(f.get(c), str) else f.get(c) for c in cols) + " |")
    return "\n".join(out)


def marca_significancia(a, n):
    if a is None or n < 30 or (isinstance(a, float) and math.isnan(a)):
        return "-"
    se = math.sqrt(0.25 / n)
    return "sí" if abs(a - 0.5) > 2 * se else "no"


# ---------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--anios", type=float, default=3, help="años de precios (default 3)")
    ap.add_argument("--meses", type=int, default=12, help="meses de noticias hacia atrás (default 12)")
    ap.add_argument("--mistral", type=int, default=0, help="titulares a comparar con Mistral (0 = no)")
    ap.add_argument("--demo", action="store_true", help="datos simulados sin internet")
    args = ap.parse_args()

    carpeta = Path(f"resultados_{datetime.now():%Y-%m-%d_%H%M}{'_DEMO' if args.demo else ''}")
    carpeta.mkdir(exist_ok=True)

    log("1/5 Precios")
    precios = precios_demo(args.anios) if args.demo else descargar_precios(args.anios)
    if not precios:
        log("No se obtuvieron precios. Revisa la conexión o los tickers.")
        return

    log("2/5 Noticias")
    noticias = noticias_demo(precios) if args.demo else descargar_noticias(args.meses)
    if noticias.empty:
        log("No se obtuvieron noticias; se evalúan solo los indicadores.")
    n_total = len(noticias)
    if not noticias.empty:
        noticias = noticias[noticias["vinculado"]].copy()

    log("3/5 Clasificación de sentimiento")
    comparacion = None
    if not noticias.empty:
        et, cf = clasificar_demo(noticias) if args.demo else clasificar_beto(noticias["titulo"].tolist())
        noticias["etiqueta"], noticias["confianza"] = et, cf
        if args.mistral and not args.demo:
            muestra = noticias.sample(min(args.mistral, len(noticias)), random_state=1)
            log(f"  comparando con Mistral en {len(muestra)} titulares (≈13 s c/u)")
            em = clasificar_mistral(muestra["titulo"].tolist())
            if em:
                b = np.array(muestra["etiqueta"].tolist()[: len(em)])
                m = np.array(em)
                po = float((b == m).mean())
                pe = sum(float((b == k).mean()) * float((m == k).mean()) for k in (-1, 0, 1))
                kappa = (po - pe) / (1 - pe) if pe < 1 else np.nan
                comparacion = {"n": len(em), "acuerdo": po, "kappa": kappa,
                               "dist_beto": {k: int((b == k).sum()) for k in (-1, 0, 1)},
                               "dist_mistral": {k: int((m == k).sum()) for k in (-1, 0, 1)}}

    log("4/5 Panel por activo y sesión")
    paneles, procesadas = [], []
    for tk, df in precios.items():
        ind = indicadores(df)
        sesiones = list(df.index)
        if not noticias.empty and (noticias["ticker"] == tk).any():
            nt = agrupar_eventos(noticias[noticias["ticker"] == tk].copy())
            nt["evento"] = tk + "-" + nt["evento"].astype(str)
            nt["sesion"] = asignar_sesion(nt, sesiones)
            sent = sentimiento_por_sesion(nt, sesiones)
            procesadas.append(nt)
        else:
            sent = pd.DataFrame(index=pd.DatetimeIndex(sesiones),
                                data={"eventos_ventana": 0.0, "S_prom": 0.0, "S_pond": 0.0, "S_dia": np.nan})
        p = ind.join(sent)
        p["ticker"] = tk
        paneles.append(p)
    panel = pd.concat(paneles)
    panel.index.name = "sesion"
    noticias = pd.concat(procesadas, ignore_index=True) if procesadas else noticias.iloc[0:0]

    # período con cobertura de noticias (para no evaluar sentimiento donde no se buscaron noticias)
    if not noticias.empty and "sesion" in noticias:
        inicio_not = pd.to_datetime(noticias["sesion"]).min()
        panel_not = panel[panel.index >= inicio_not].copy()
    else:
        panel_not = panel.iloc[0:0].copy()

    log("5/5 Métricas")
    filas_ind = [fila_metricas(panel, c) for c in CANDIDATOS_IND]
    base = {"serie": "siempre al alza (referencia)"}
    for h in HORIZONTES:
        y = panel[f"fwd{h}"].dropna()
        y = y[y != 0]
        base[f"acierto_{h}d"] = float((y > 0).mean())
        base[f"n_{h}d"] = len(y)
    filas_ind.append(base)

    filas_sent = []
    if len(panel_not):
        for c in ["S_prom", "S_pond"]:
            filas_sent.append(fila_metricas(panel_not, c))
        conc, n_conc = acierto(panel_not["S_dia"], panel_not["ret0"])

    corr = panel[CANDIDATOS_IND].corr()

    filas_comb = []
    if len(panel_not):
        for ind_c in CANDIDATOS_IND:
            for (w1, w2) in PESOS:
                col = f"senal_{ind_c}_{w1}_{w2}"
                panel_not[col] = w1 * panel_not["S_pond"] + w2 * panel_not[ind_c]
                f = fila_metricas(panel_not, col)
                f["indicador"], f["w1"], f["w2"] = ind_c, w1, w2
                filas_comb.append(f)
                del panel_not[col]

    # ------------------------------------------------------------ informe
    md = []
    md.append(f"# Resultados de las pruebas de la señal{' (DEMO, datos simulados)' if args.demo else ''}\n")
    md.append(f"Ejecutado: {datetime.now():%Y-%m-%d %H:%M}. Activos con precios: {len(precios)}. "
              f"Sesiones totales: {len(panel)}. Ventana de sentimiento: {VENTANA} días hábiles. "
              f"Cierre usado para asignar noticias: {CIERRE[0]:02d}:{CIERRE[1]:02d} ({ZONA}).\n")
    if n_total:
        md.append(f"Noticias: {n_total} titulares descargados, {len(noticias)} vinculados por alias "
                  f"({len(noticias) / n_total:.0%}), {noticias['evento'].nunique()} eventos tras agrupar "
                  f"duplicados. Desde {pd.to_datetime(noticias['sesion']).min():%Y-%m-%d}.\n")
        dist = noticias["etiqueta"].value_counts().to_dict()
        md.append(f"Clases de sentimiento (BETO): positivas {dist.get(1, 0)}, neutras {dist.get(0, 0)}, "
                  f"negativas {dist.get(-1, 0)}. Confianza media {noticias['confianza'].mean():.2f}.\n")
        por_tk = noticias.groupby("ticker")["evento"].nunique().to_dict()
        md.append("Eventos por activo: " + ", ".join(f"{k} {v}" for k, v in por_tk.items()) + ".\n")
        if len(panel_not):
            cob = float((panel_not["eventos_ventana"] > 0).mean())
            md.append(f"Cobertura: en el {cob:.0%} de las sesiones-activo hay al menos un evento en la ventana; "
                      f"en el {1 - cob:.0%} restante el sentimiento queda en 0 y la señal depende solo del indicador.\n")

    md.append("\n## 1. Indicadores técnicos normalizados a [-1, 1]\n")
    md.append("Acierto = proporción de sesiones en que el signo del indicador coincide con el signo del retorno "
              "posterior. 'Distinto de 50%' marca si el acierto se aleja de 50% más de dos errores estándar "
              "(los retornos a 5 días se traslapan, así que esa marca es optimista). La fila de referencia es el "
              "acierto de decir siempre 'al alza'.\n")
    cols = ["serie", "acierto_1d", "spearman_1d", "acierto_5d", "spearman_5d", "saturado_%", "cerca_de_0_%",
            "cambios_signo_mes", "n_1d"]
    md.append(tabla_md(filas_ind, cols))
    md.append("\n\nDistinto de 50% (1d / 5d): " + "; ".join(
        f"{f['serie']} {marca_significancia(f.get('acierto_1d'), f.get('n_1d', 0))}/"
        f"{marca_significancia(f.get('acierto_5d'), f.get('n_5d', 0))}" for f in filas_ind[:-1]) + "\n")
    md.append("\nCorrelación entre indicadores (Pearson):\n")
    md.append("| | " + " | ".join(corr.columns) + " |\n|" + "---|" * (len(corr.columns) + 1))
    for r in corr.index:
        md.append(f"| {r} | " + " | ".join(f"{corr.loc[r, c]:.2f}" for c in corr.columns) + " |")

    md.append("\n\n## 2. Agregación del sentimiento\n")
    if filas_sent:
        md.append(f"Concordancia del mismo día (sentimiento de las noticias de una sesión vs. signo del retorno "
                  f"de esa sesión): {fmt(conc)} en {n_conc} sesiones "
                  f"(distinto de 50%: {marca_significancia(conc, n_conc)}). Mide si el clasificador capta la "
                  f"dirección de la noticia, no si predice.\n")
        md.append(tabla_md(filas_sent, cols))
        a, b = panel_not["S_prom"], panel_not["S_pond"]
        m = panel_not["eventos_ventana"] > 0
        md.append(f"\n\nS_prom vs S_pond: correlación {a[m].corr(b[m]):.3f}; "
                  f"distinto signo en {float((np.sign(a[m]) != np.sign(b[m])).mean()):.1%} de las sesiones con noticias.\n")
    else:
        md.append("Sin noticias suficientes.\n")

    md.append("\n## 3. Señal combinada (sentimiento ponderado por confianza + indicador)\n")
    md.append("Solo en el período con noticias. Sirve para ver cuánto cambia el comportamiento con los pesos, "
              "no para elegir los pesos que mejor 'aciertan' (eso sería sobreajustar a esta muestra).\n")
    if filas_comb:
        md.append(tabla_md(filas_comb, ["indicador", "w1", "w2", "acierto_1d", "acierto_5d", "spearman_5d",
                                        "cambios_signo_mes", "n_1d"]))
    md.append("\n")

    if comparacion:
        md.append("\n## 4. BETO vs. Mistral (misma muestra de titulares)\n")
        md.append(f"Titulares: {comparacion['n']}. Acuerdo: {comparacion['acuerdo']:.1%}. "
                  f"Kappa de Cohen: {fmt(comparacion['kappa'])}. "
                  f"BETO (neg/neu/pos): {comparacion['dist_beto']}. Mistral: {comparacion['dist_mistral']}.\n")

    (carpeta / "resultados.md").write_text("\n".join(md), encoding="utf-8")
    if not noticias.empty:
        cols_n = [c for c in ["ticker", "titulo", "medio", "publicado_utc", "sesion", "evento",
                              "etiqueta", "confianza", "url"] if c in noticias]
        noticias[cols_n].sort_values(["ticker", "publicado_utc"]).to_csv(
            carpeta / "noticias.csv", index=False, encoding="utf-8-sig")
    panel.to_csv(carpeta / "panel.csv", encoding="utf-8-sig")
    log(f"Listo. Resultados en {carpeta.resolve()}")
    log("Sube resultados.md (y noticias.csv si puedes) al chat.")


if __name__ == "__main__":
    main()
