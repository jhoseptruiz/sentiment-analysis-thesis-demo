# -*- coding: utf-8 -*-
"""Carga datos reales en la base del prototipo y genera db/datos.sql.gz.

Hace, una sola vez, lo que en el sistema harían los procesos programados (CU_20 a CU_25):
catálogo, precios, referencias, noticias vinculadas y clasificadas, y señales por defecto.
- Precios y referencias: Yahoo Finanzas. Se descartan las jornadas en que más de la mitad de los emisores
  repite el cierre (Yahoo congeló los .SN en jul-oct 2026), como haría el control de calidad del proceso.
- Noticias: titulares de Google News (2025-01 a 2026-11) con su clasificación fuera de muestra
  (BETO + FinancES v2, ventana expansiva): ningún titular fue clasificado por un modelo que lo vio al entrenar.

Uso (con la base levantada en 127.0.0.1:55432):
  .venv/bin/python carga/cargar.py
"""
import os
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
import yfinance as yf

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import senal as S  # noqa: E402

TESIS = Path.home() / "tesis"
DSN = os.environ.get("DATABASE_URL", "postgresql://plataforma:plataforma@127.0.0.1:55432/plataforma")
HASTA = "2026-11-20"  # última jornada descargada (el 20-11 viene congelado y se descarta solo)

CATALOGO = {  # símbolo Yahoo: (nombre, sector)
    "AGUAS-A.SN": ("Aguas Andinas", "Servicios básicos"), "ANDINA-B.SN": ("Embotelladora Andina", "Consumo"),
    "BCI.SN": ("Banco de Crédito e Inversiones", "Bancos"), "BSANTANDER.SN": ("Banco Santander Chile", "Bancos"),
    "CAP.SN": ("CAP", "Materiales"), "CCU.SN": ("Compañía Cervecerías Unidas", "Consumo"),
    "CENCOMALLS.SN": ("Cencosud Shopping", "Inmobiliario"), "CENCOSUD.SN": ("Cencosud", "Consumo"),
    "CHILE.SN": ("Banco de Chile", "Bancos"), "CMPC.SN": ("Empresas CMPC", "Materiales"),
    "COLBUN.SN": ("Colbún", "Servicios básicos"), "CONCHATORO.SN": ("Viña Concha y Toro", "Consumo"),
    "COPEC.SN": ("Empresas Copec", "Energía"), "ECL.SN": ("Engie Energía Chile", "Servicios básicos"),
    "ENELAM.SN": ("Enel Américas", "Servicios básicos"), "ENELCHILE.SN": ("Enel Chile", "Servicios básicos"),
    "ENTEL.SN": ("Entel", "Telecomunicaciones"), "FALABELLA.SN": ("Falabella", "Consumo"),
    "IAM.SN": ("Inversiones Aguas Metropolitanas", "Servicios básicos"), "ILC.SN": ("Inversiones La Construcción", "Financiero"),
    "ITAUCL.SN": ("Banco Itaú Chile", "Bancos"), "LTM.SN": ("Latam Airlines Group", "Transporte"),
    "MALLPLAZA.SN": ("Plaza S.A. (Mallplaza)", "Inmobiliario"), "PAMPA.SN": ("Pampa Investments", "Holding"),
    "PARAUCO.SN": ("Parque Arauco", "Inmobiliario"), "QUINENCO.SN": ("Quiñenco", "Holding"),
    "RIPLEY.SN": ("Ripley Corp", "Consumo"), "SALFACORP.SN": ("Salfacorp", "Construcción"),
    "SMU.SN": ("SMU", "Consumo"), "SQM-B.SN": ("Sociedad Química y Minera (serie B)", "Materiales"),
    "VAPORES.SN": ("Compañía Sudamericana de Vapores", "Transporte"),
}
REFERENCIAS = {"IPSA": "CFMITNIPSA.SN", "SP500": "^GSPC", "USDCLP": "CLP=X", "COBRE": "HG=F",
               "NASDAQ": "^IXIC", "DOWJONES": "^DJI", "BOVESPA": "^BVSP", "EURCLP": "EURCLP=X", "ORO": "GC=F", "BRENT": "BZ=F"}
SIGUE = ["SQM-B", "FALABELLA", "LTM", "COPEC", "CHILE", "CENCOSUD"]


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s)).strip()


def bajar(tk):
    df = yf.download(tk, start="2022-11-01", end=HASTA, auto_adjust=True, progress=False, threads=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df[["Open", "High", "Low", "Close", "Volume"]].dropna()


def main():
    print("descargando precios…")
    P = {tk: bajar(tk) for tk in CATALOGO}
    C = pd.DataFrame({tk: d["Close"] for tk, d in P.items()}).sort_index()
    congeladas = set(C.index[(C.diff() == 0).mean(axis=1) > 0.5])
    print("jornadas congeladas descartadas:", len(congeladas))
    R = {nom: bajar(tk) for nom, tk in REFERENCIAS.items()}

    N = pd.read_csv(TESIS / "sentimiento" / "predicciones_oof.csv")
    N["ticker"] = N["ticker"].str.replace("?", "", regex=False)
    CR = pd.concat([pd.read_csv(f, usecols=["ticker", "titulo", "medio", "url"])
                    for f in (TESIS / "etiquetado" / "ampliacion" / "crudo").glob("*.csv")])
    CR["ticker"] = CR["ticker"].str.replace("?", "", regex=False)
    N = N.merge(CR.drop_duplicates(["ticker", "titulo"]), on=["ticker", "titulo"], how="inner")
    N["pub"] = pd.to_datetime(N["publicado_utc"], utc=True, format="mixed")
    probs = N[["p_neg", "p_neu", "p_pos"]].to_numpy()
    N["clase"] = np.where(N["p_norel"] >= 0.5, "no_relevante", np.array(["negativa", "neutra", "positiva"])[probs.argmax(1)])
    N["prob"] = np.where(N["clase"] == "no_relevante", N["p_norel"], probs.max(1))
    N["medio"] = N["medio"].fillna("Sin medio").str.slice(0, 80)

    with psycopg.connect(DSN, autocommit=False) as cx, cx.cursor() as cur:
        cur.execute("UPDATE referencia SET nombre = 'ETF MSCI IPSA', fuente = 'Yahoo Finanzas (ETF, aprox. del índice)' WHERE codigo = 'IPSA'")
        cur.execute("UPDATE referencia SET nombre = 'USD/CLP' WHERE codigo = 'USDCLP'")
        cur.execute("UPDATE referencia SET fuente = 'Yahoo Finanzas' WHERE codigo IN ('SP500', 'USDCLP', 'COBRE', 'NASDAQ', 'DOWJONES', 'BOVESPA', 'EURCLP', 'ORO', 'BRENT')")
        # catálogo
        ids = {}
        for tk, (nombre, sector) in CATALOGO.items():
            cur.execute("INSERT INTO activo (simbolo, nombre, sector, ingreso) VALUES (%s, %s, %s, '2026-09-01') RETURNING id",
                        (tk.replace(".SN", ""), nombre, sector))
            ids[tk] = cur.fetchone()[0]
        # precios
        filas = []
        for tk, d in P.items():
            d = d[~d.index.isin(congeladas)]
            for f, r in d.iterrows():
                o, h, lo, c, v = (float(r.Open), float(r.High), float(r.Low), float(r.Close), int(r.Volume))
                h, lo = max(h, o, c, lo), min(lo, o, c)
                if c > 0:
                    filas.append((ids[tk], f.date(), o, h, lo, c, max(v, 0)))
        with cur.copy("COPY precio_diario (activo_id, fecha, apertura, maximo, minimo, cierre, volumen) FROM STDIN") as cp:
            for fila in filas:
                cp.write_row(fila)
        print("precios:", len(filas))
        # referencias
        for cod, d in R.items():
            cur.execute("SELECT id FROM referencia WHERE codigo = %s", (cod,))
            rid = cur.fetchone()[0]
            d = d[d["Close"].diff() != 0] if cod == "IPSA" else d
            cur.executemany("INSERT INTO valor_referencia (referencia_id, fecha, valor) VALUES (%s, %s, %s)",
                            [(rid, f.date(), float(v)) for f, v in d["Close"].items()])
        # modelo
        cur.execute("INSERT INTO modelo (nombre, version, tipo, licencia, en_produccion) VALUES "
                    "('BETO + FinancES', 'v2-fuera-de-muestra', 'clasificador', 'CC BY-NC 4.0', TRUE) RETURNING id")
        mid = cur.fetchone()[0]
        # fuentes (una por medio, obtenidas por búsqueda por emisor)
        fid = {}
        for medio in sorted(N["medio"].unique()):
            cur.execute("INSERT INTO fuente (nombre, url, tipo) VALUES (%s, 'https://news.google.com/rss/search', 'busqueda_emisor') RETURNING id", (medio,))
            fid[medio] = cur.fetchone()[0]
        # noticias, eventos y vínculos
        sesiones = {tk: P[tk].index[~P[tk].index.isin(congeladas)] for tk in P}
        evento_de, noticia_de = {}, {}
        n_vinc = 0
        for r in N.sort_values("pub").itertuples():
            tk = r.ticker
            if tk not in ids:
                continue
            clave = norm(r.titulo)
            if clave not in evento_de:
                cur.execute("INSERT INTO evento (primera_publicacion) VALUES (%s) RETURNING id", (r.pub,))
                evento_de[clave] = cur.fetchone()[0]
            if r.url not in noticia_de:
                cur.execute("INSERT INTO noticia (fuente_id, evento_id, titulo, url, publicada_en, obtenida_en) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                            (fid[r.medio], evento_de[clave], r.titulo, r.url, r.pub, r.pub))
                noticia_de[r.url] = cur.fetchone()[0]
            # jornada asignada: después del cierre (16:00 Santiago) cuenta para la sesión siguiente
            local = r.pub.tz_convert("America/Santiago")
            dia = pd.Timestamp(local.date()) + (pd.Timedelta(days=1) if local.hour >= 16 else pd.Timedelta(0))
            ses = sesiones[tk]
            k = ses.searchsorted(dia)
            if k >= len(ses):
                continue
            cur.execute("INSERT INTO noticia_activo (noticia_id, activo_id, jornada, estado, clase, probabilidad, modelo_id) "
                        "VALUES (%s, %s, %s, 'clasificada', %s, %s, %s) ON CONFLICT DO NOTHING",
                        (noticia_de[r.url], ids[tk], ses[k].date(), r.clase, round(float(r.prob), 4), mid))
            n_vinc += 1
        print("noticias:", len(noticia_de), "eventos:", len(evento_de), "vínculos:", n_vinc)
        # señales por defecto (CU_25): una por activo y jornada desde 2025
        cur.execute("""SELECT na.activo_id, na.jornada, n.evento_id, na.clase FROM noticia_activo na JOIN noticia n ON n.id = na.noticia_id
                       WHERE na.clase IN ('positiva', 'neutra', 'negativa')""")
        ev = pd.DataFrame(cur.fetchall(), columns=["activo_id", "jornada", "evento_id", "clase"])
        ev["s"] = ev["clase"].map(S.VALOR_CLASE)
        ev = ev.groupby(["activo_id", "jornada", "evento_id"], as_index=False)["s"].mean()  # un evento = un voto
        ev["jornada"] = pd.to_datetime(ev["jornada"])
        n_sen = 0
        for tk, aid in ids.items():
            c = P[tk]["Close"][~P[tk].index.isin(congeladas)]
            tec = S.cruce_medias(c)
            sent, n = S.sentimiento(c.index, ev[ev["activo_id"] == aid][["jornada", "s"]])
            val = S.senal(sent, tec)
            ok = tec.notna() & (c.index >= "2025-01-01")
            rows = [(aid, f.date(), "cruce_medias", 0.5, round(float(sent[f]), 4), round(float(tec[f]), 4), round(float(val[f]), 4), int(n[f]))
                    for f in c.index[ok]]
            cur.executemany("INSERT INTO senal (activo_id, fecha, indicador, w1, sentimiento, tecnico, valor, n_eventos) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)", rows)
            n_sen += len(rows)
        print("señales:", n_sen)
        # usuario de demostración (plan Normal) y sus activos seguidos
        cur.execute("INSERT INTO usuario (nombre, correo, hash_contrasena, plan_id) SELECT 'Usuario de demostración', 'demo@ejemplo.cl', "
                    "'prototipo-sin-autenticacion', id FROM plan WHERE nombre = 'Normal' RETURNING id")
        uid = cur.fetchone()[0]
        for sim in SIGUE:
            cur.execute("INSERT INTO seguimiento (usuario_id, activo_id, desde) SELECT %s, id, now() - make_interval(mins => %s) FROM activo WHERE simbolo = %s", (uid, 10 - SIGUE.index(sim), sim))
        import demo  # cuenta de demostración en plan Pro: indicadores, alertas y notificaciones
        print("notificaciones:", demo.preparar(cur))
        cx.commit()
    print("ok")


if __name__ == "__main__":
    main()
