"""Amplía el corpus de titulares: los 31 emisores del MSCI IPSA (composición del 1-sep-2026), 3 años
hacia atrás, en ventanas de 15 días en Google News (cada consulta devuelve como máximo ~100 resultados).

- Se puede retomar: cada emisor queda en ampliacion/crudo/<ticker>.csv y no se vuelve a descargar.
- Al final consolida en ampliacion/titulares_nuevos.csv:
  solo titulares que nombran a la empresa (alias), sin duplicados (título normalizado + emisor)
  y sin los 2.351 ya etiquetados.

Uso:  python recolectar_noticias.py            (descarga lo que falte y consolida)
      python recolectar_noticias.py consolidar (solo consolida)
"""
import csv
import re
import sys
import time
import unicodedata
import urllib.parse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import feedparser

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI.parent / "etiquetado" / "ampliacion"
CRUDO = SALIDA / "crudo"
YA_ETIQUETADOS = AQUI.parent / "etiquetado" / "titulares.csv"
ANIOS, DIAS_VENTANA = 3, 15
HOY = date(2026, 11, 22)

# id (ticker de Yahoo, verificar los marcados con ?): (nombre que verá el clasificador, consulta, alias)
EMISORES = {
    "AGUAS-A.SN":     ("Aguas Andinas", '"Aguas Andinas"', ["aguas andinas"]),
    "CHILE.SN":       ("Banco de Chile", '"Banco de Chile"', ["banco de chile", "bchile"]),
    "BCI.SN":         ("BCI", '"Bci" OR "Banco de Crédito e Inversiones"', ["bci", "banco de credito e inversiones"]),
    "ITAUCL.SN":      ("Itaú Chile", '"Itaú Chile" OR "Banco Itaú"', ["itau"]),
    "BSANTANDER.SN":  ("Santander", '"Santander Chile"', ["santander"]),
    "CAP.SN":         ("CAP", '"Grupo CAP" OR "CAP Minería" OR Huachipato OR "CAP S.A."', ["cap", "huachipato"]),
    "CENCOSUD.SN":    ("Cencosud", '"Cencosud"', ["cencosud"]),
    "CENCOMALLS.SN":  ("Cencosud Shopping", '"Cencosud Shopping"', ["cencosud shopping", "cencomalls"]),
    "CCU.SN":         ("CCU", '"CCU"', ["ccu"]),
    "VAPORES.SN":     ("CSAV", '"CSAV" OR "Sudamericana de Vapores"', ["csav", "vapores"]),
    "COLBUN.SN":      ("Colbún", '"Colbún" energía OR eléctrica OR generadora', ["colbun"]),
    "CONCHATORO.SN":  ("Concha y Toro", '"Concha y Toro"', ["concha y toro", "conchatoro"]),
    "ANDINA-B.SN":    ("Embotelladora Andina", '"Embotelladora Andina" OR "Coca-Cola Andina"', ["embotelladora andina", "coca cola andina", "andina"]),
    "CMPC.SN":        ("CMPC", '"CMPC"', ["cmpc"]),
    "COPEC.SN":       ("Copec", '"Copec"', ["copec"]),
    "ENELAM.SN":      ("Enel Américas", '"Enel Américas"', ["enel americas"]),
    "ENELCHILE.SN":   ("Enel Chile", '"Enel Chile"', ["enel chile", "enel"]),
    "ECL.SN":         ("Engie Energía Chile", '"Engie Chile" OR "Engie Energía"', ["engie"]),
    "ENTEL.SN":       ("Entel", '"Entel"', ["entel"]),
    "FALABELLA.SN":   ("Falabella", '"Falabella"', ["falabella"]),
    "IAM.SN":         ("Aguas Metropolitanas", '"Inversiones Aguas Metropolitanas"', ["aguas metropolitanas", "iam"]),
    "ILC.SN":         ("ILC", '"ILC" OR "Inversiones La Construcción"', ["ilc", "inversiones la construccion"]),
    "LTM.SN":         ("Latam", '"Latam Airlines"', ["latam"]),
    "PAMPA.SN?":      ("Pampa Investments", '"Pampa Investments" OR "Oro Blanco" OR "Pampa Calichera"', ["pampa investments", "oro blanco", "pampa calichera"]),
    "PARAUCO.SN":     ("Parque Arauco", '"Parque Arauco"', ["parque arauco", "parauco"]),
    "MALLPLAZA.SN":   ("Mallplaza", '"Mallplaza" OR "Plaza S.A."', ["mallplaza", "mall plaza", "plaza s a"]),
    "QUINENCO.SN":    ("Quiñenco", '"Quiñenco"', ["quinenco"]),
    "RIPLEY.SN":      ("Ripley", '"Ripley" Chile', ["ripley"]),
    "SALFACORP.SN":   ("Salfacorp", '"Salfacorp" OR "Salfa"', ["salfacorp", "salfa"]),
    "SMU.SN":         ("SMU", '"SMU" supermercados OR Unimarc', ["smu", "unimarc"]),
    "SQM-B.SN":       ("SQM", '"SQM"', ["sqm", "soquimich"]),
}
CAMPOS = ["ticker", "empresa", "titulo", "medio", "publicado_utc", "url", "n_consulta"]


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s)).strip()


def nombra(titulo, alias):
    t = f" {norm(titulo)} "
    return any(f" {a} " in t for a in alias)


def consultar(q):
    url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(q)
           + "&hl=es-419&gl=CL&ceid=CL:es-419")
    for intento in range(5):
        try:
            feed = feedparser.parse(url, agent="Mozilla/5.0")
            estado = getattr(feed, "status", 200)
            if estado in (429, 503):
                print(f"    limitado ({estado}), espero {60 * (intento + 1)} s", flush=True)
                time.sleep(60 * (intento + 1)); continue
            return feed.entries
        except Exception as e:  # noqa: BLE001
            print(f"    error {e!r}, reintento", flush=True); time.sleep(10)
    return None


def descargar(tk, nombre, consulta):
    destino = CRUDO / f"{tk.replace('?', '')}.csv"
    if destino.exists():
        return
    filas, vistos, cont = [], set(), {"saturadas": 0, "fallidas": 0, "consultas": 0}

    def ventana(ini, fin):
        entradas = consultar(f"{consulta} after:{ini:%Y-%m-%d} before:{fin:%Y-%m-%d}")
        cont["consultas"] += 1; time.sleep(1.5)
        if entradas is None:
            cont["fallidas"] += 1; return
        if len(entradas) >= 95 and (fin - ini).days > 2:   # tope de Google News: se parte la ventana
            medio_ = ini + (fin - ini) / 2
            ventana(medio_, fin); ventana(ini, medio_); return
        cont["saturadas"] += len(entradas) >= 95
        for e in entradas:
            if not getattr(e, "published_parsed", None):
                continue
            medio = e.get("source", {}).get("title", "") if isinstance(e.get("source"), dict) else ""
            titulo = e.title
            if medio and titulo.endswith(" - " + medio):
                titulo = titulo[: -len(medio) - 3]
            clave = norm(titulo)
            if clave in vistos:
                continue
            vistos.add(clave)
            filas.append({"ticker": tk, "empresa": nombre, "titulo": titulo.strip(), "medio": medio,
                          "publicado_utc": datetime(*e.published_parsed[:6], tzinfo=timezone.utc).isoformat(),
                          "url": e.link, "n_consulta": len(entradas)})

    fin = HOY
    inicio_total = HOY - timedelta(days=365 * ANIOS)
    while fin > inicio_total:
        ini = fin - timedelta(days=DIAS_VENTANA)
        ventana(ini, fin)
        fin = ini
    tmp = destino.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, CAMPOS); w.writeheader(); w.writerows(filas)
    tmp.rename(destino)
    print(f"  {tk}: {len(filas)} titulares · consultas {cont['consultas']} · saturadas {cont['saturadas']} · fallidas {cont['fallidas']}", flush=True)


def consolidar():
    ya = set()
    with open(YA_ETIQUETADOS, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ya.add((r["ticker"], norm(r["titulo"])))
    vistos, salida, resumen = set(), [], []
    for tk, (nombre, _, alias) in EMISORES.items():
        p = CRUDO / f"{tk.replace('?', '')}.csv"
        if not p.exists():
            continue
        brutos = list(csv.DictReader(open(p, encoding="utf-8")))
        n_alias = n_ya = 0
        for r in brutos:
            if not nombra(r["titulo"], alias):
                continue
            n_alias += 1
            clave = (tk, norm(r["titulo"]))
            if clave in ya:
                n_ya += 1; continue
            if clave in vistos:
                continue
            vistos.add(clave); salida.append(r)
        resumen.append((tk, len(brutos), n_alias, n_ya))
    salida.sort(key=lambda r: (r["publicado_utc"], r["ticker"]))
    with open(SALIDA / "titulares_nuevos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["id"] + CAMPOS[:-1]); w.writeheader()
        for i, r in enumerate(salida):
            w.writerow({"id": f"n{i}", **{k: r[k] for k in CAMPOS[:-1]}})
    print(f"{'emisor':16} {'brutos':>7} {'nombran':>8} {'ya etiq.':>9}")
    for tk, b, a, y in resumen:
        print(f"{tk:16} {b:7} {a:8} {y:9}")
    print(f"Total nuevos para etiquetar: {len(salida)}")


if __name__ == "__main__":
    CRUDO.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:] != ["consolidar"]:
        for tk, (nombre, consulta, _) in EMISORES.items():
            print(f"descargando {tk} ...", flush=True)
            descargar(tk, nombre, consulta)
    consolidar()
