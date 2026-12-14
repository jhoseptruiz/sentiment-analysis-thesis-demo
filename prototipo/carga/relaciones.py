# -*- coding: utf-8 -*-
"""Carga el mapa de relaciones de la demostración (CU_14): alias, empresas y relaciones.

Hace, una sola vez, lo que en el sistema harían los procesos programados:
- Alias (RF-20): los mismos con que se recolectaron y vincularon las noticias (sentimiento/recolectar_noticias.py).
- Apariciones conjuntas (RF-29): datos reales. Pares de emisores que nombra un mismo titular, contados en la
  ventana y con el umbral de abajo. RF-29 usa 90 días; el corpus del prototipo trae pocas noticias por emisor,
  así que la demostración usa 365 (es un parámetro de configuración).
- Relaciones comerciales propuestas (RF-31): DEMOSTRACIÓN de la extracción con LLM. carga/relaciones_llm.csv tiene,
  por titular, la relación que un LLM (Claude) leyó en él (proveedor, competidor, controlador o alianza). Se agrupan por
  par y tipo y se guardan como 'propuesta', fuente 'llm', con los titulares de respaldo al final del campo respaldo
  ([noticias:id,id,...]). Las alianzas no se cargan: RF-27 no tiene ese tipo.
- Relaciones de propiedad (RF-28): DEMOSTRACIÓN. Unas pocas relaciones de control conocidas públicamente,
  cargadas a mano; en el sistema vienen del registro de accionistas de la CMF y de GLEIF. Se marcan como tales
  en el campo respaldo. No se inventan identificadores LEI.

Uso (con la base levantada en 127.0.0.1:55432):  .venv/bin/python carga/relaciones.py
Después, para que quede en db/datos.sql.gz:     CONTENEDOR=prototipo-tesis-db-1 carga/exportar.sh
"""
import collections
import csv
import os
import sys
from datetime import timedelta
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.alias import nombrados, normalizar, pares  # noqa: E402

DSN = os.environ.get("DATABASE_URL", "postgresql://plataforma:plataforma@127.0.0.1:55432/plataforma")
VENTANA_DIAS, UMBRAL = 365, 3

ALIAS = {  # símbolo: alias (los de recolectar_noticias.py)
    "AGUAS-A": ["aguas andinas"], "CHILE": ["banco de chile", "bchile"], "BCI": ["bci", "banco de credito e inversiones"],
    "ITAUCL": ["itau"], "BSANTANDER": ["santander"], "CAP": ["cap", "huachipato"], "CENCOSUD": ["cencosud"],
    "CENCOMALLS": ["cencosud shopping", "cencomalls"], "CCU": ["ccu"], "VAPORES": ["csav", "vapores"], "COLBUN": ["colbun"],
    "CONCHATORO": ["concha y toro", "conchatoro"], "ANDINA-B": ["embotelladora andina", "coca cola andina", "andina"],
    "CMPC": ["cmpc"], "COPEC": ["copec"], "ENELAM": ["enel americas"], "ENELCHILE": ["enel chile", "enel"], "ECL": ["engie"],
    "ENTEL": ["entel"], "FALABELLA": ["falabella"], "IAM": ["aguas metropolitanas", "iam"],
    "ILC": ["ilc", "inversiones la construccion"], "LTM": ["latam"], "PAMPA": ["pampa investments", "oro blanco", "pampa calichera"],
    "PARAUCO": ["parque arauco", "parauco"], "MALLPLAZA": ["mallplaza", "mall plaza", "plaza s a"], "QUINENCO": ["quinenco"],
    "RIPLEY": ["ripley"], "SALFACORP": ["salfacorp", "salfa"], "SMU": ["smu", "unimarc"], "SQM-B": ["sqm", "soquimich"],
}

EXTERNAS = ["Heineken N.V.", "Enel S.p.A.", "Engie S.A.", "Itaú Unibanco", "Banco Santander S.A.", "AntarChile"]

DEMO = "Demostración: relación de control conocida públicamente, cargada a mano. En el sistema proviene de {}."
CMF, GLEIF = "los registros de accionistas de la CMF (RF-28)", "GLEIF (RF-28)"
PROPIEDAD = [  # (origen, destino, tipo, fuente, detalle)
    ("QUINENCO", "CHILE", "controlador", "cmf", "Controla el Banco de Chile a través de LQIF."),
    ("QUINENCO", "CCU", "controlador", "cmf", "Controla CCU en conjunto con Heineken, a través de IRSA."),
    ("Heineken N.V.", "CCU", "controlador", "gleif", "Controla CCU en conjunto con Quiñenco, a través de IRSA."),
    ("QUINENCO", "VAPORES", "controlador", "cmf", "Accionista controlador de CSAV."),
    ("CENCOSUD", "CENCOMALLS", "controlador", "cmf", "Accionista controlador de Cencosud Shopping."),
    ("FALABELLA", "MALLPLAZA", "controlador", "cmf", "Accionista controlador de Plaza S.A."),
    ("IAM", "AGUAS-A", "controlador", "cmf", "Accionista controlador de Aguas Andinas."),
    ("AntarChile", "COPEC", "controlador", "cmf", "Accionista controlador de Empresas Copec."),
    ("Enel S.p.A.", "ENELCHILE", "controlador", "gleif", "Matriz de Enel Chile."),
    ("Enel S.p.A.", "ENELAM", "controlador", "gleif", "Matriz de Enel Américas."),
    ("Engie S.A.", "ECL", "controlador", "gleif", "Matriz de Engie Energía Chile."),
    ("Itaú Unibanco", "ITAUCL", "controlador", "gleif", "Matriz de Banco Itaú Chile."),
    ("Banco Santander S.A.", "BSANTANDER", "controlador", "gleif", "Matriz de Banco Santander Chile."),
    ("CMPC", "COLBUN", "grupo_economico", "cmf", "Ambas tienen como controlador al grupo Matte."),
]


def tipo_alias(texto, simbolo, nombre):
    if texto == normalizar(nombre).strip():
        return "nombre_legal"
    if texto.replace(" ", "") == simbolo.lower().replace("-", ""):
        return "nemotecnico"
    return "sigla" if len(texto) <= 4 else "marca"


def cargar(cur):
    cur.execute("SELECT id, simbolo, nombre FROM activo")
    activos = {s: (i, n) for i, s, n in cur.fetchall()}
    falta = set(ALIAS) - set(activos)
    assert not falta, f"símbolos sin activo: {falta}"
    cur.execute("DELETE FROM relacion"); cur.execute("DELETE FROM documento"); cur.execute("DELETE FROM empresa"); cur.execute("DELETE FROM alias")
    for s, textos in ALIAS.items():
        aid, nombre = activos[s]
        cur.executemany("INSERT INTO alias (activo_id, texto, tipo, origen) VALUES (%s, %s, %s, 'configuracion')",
                        [(aid, t, tipo_alias(t, s, nombre)) for t in textos])
    # empresas: una por activo del catálogo y las matrices extranjeras o no listadas
    emp = {}
    for s, (aid, nombre) in activos.items():
        cur.execute("INSERT INTO empresa (nombre, activo_id) VALUES (%s, %s) RETURNING id", (nombre, aid)); emp[s] = cur.fetchone()[0]
    for n in EXTERNAS:
        cur.execute("INSERT INTO empresa (nombre) VALUES (%s) RETURNING id", (n,)); emp[n] = cur.fetchone()[0]
    for o, d, tipo, fuente, detalle in PROPIEDAD:
        cur.execute("""INSERT INTO relacion (origen_id, destino_id, tipo, fuente, respaldo, estado, actualizada_en)
                       VALUES (%s, %s, %s, %s, %s, 'publicada', '2026-11-15 03:00+00')""",
                    (emp[o], emp[d], tipo, fuente, f"{detalle} {DEMO.format(CMF if fuente == 'cmf' else GLEIF)}"))
    # apariciones conjuntas (RF-29), con los titulares reales
    cur.execute("SELECT max(publicada_en) FROM noticia"); fin = cur.fetchone()[0]
    cur.execute("SELECT titulo FROM noticia WHERE publicada_en > %s", (fin - timedelta(days=VENTANA_DIAS),))
    conteo = collections.Counter()
    for (titulo,) in cur.fetchall():
        for p in pares(nombrados(titulo, ALIAS)):
            conteo[p] += 1
    sobre = [(p, n) for p, n in conteo.items() if n >= UMBRAL]
    cur.executemany("""INSERT INTO relacion (origen_id, destino_id, tipo, fuente, respaldo, estado, actualizada_en)
                       VALUES (%s, %s, 'aparicion_conjunta', 'noticias', %s, 'publicada', %s)""",
                    [(emp[a], emp[b], f"{n} noticias de los últimos {VENTANA_DIAS} días las mencionan a ambas.", fin) for (a, b), n in sobre])
    return len(PROPIEDAD), len(sobre), sorted(sobre, key=lambda x: -x[1])


def cargar_llm(cur, ruta=Path(__file__).resolve().parent / "relaciones_llm.csv"):
    """Relaciones comerciales leídas en titulares (RF-31): una fila por par y tipo, como propuesta del LLM."""
    cur.execute("SELECT a.simbolo, e.id FROM empresa e JOIN activo a ON a.id = e.activo_id")
    emp = dict(cur.fetchall())
    cur.execute("SELECT nombre, id FROM empresa WHERE activo_id IS NULL")
    externas = dict(cur.fetchall())
    cur.execute("SELECT max(publicada_en) FROM noticia"); fin = cur.fetchone()[0]

    def empresa(x):
        if x in emp:
            return emp[x]
        if x not in externas:
            cur.execute("INSERT INTO empresa (nombre) VALUES (%s) RETURNING id", (x,)); externas[x] = cur.fetchone()[0]
        return externas[x]

    filas = [l for l in open(ruta, encoding="utf-8") if l.strip() and not l.startswith("#")]
    grupos, alianzas = collections.OrderedDict(), 0
    for f in csv.DictReader(filas, delimiter="|"):
        if f["tipo"] == "alianza":
            alianzas += 1; continue
        a, b = f["A"], f["B"]
        if f["tipo"] == "competidor" and b < a:
            a, b = b, a  # la competencia no tiene dirección
        g = grupos.setdefault((a, b, f["tipo"]), {"ids": [], "detalles": collections.Counter()})
        if int(f["noticia_id"]) not in g["ids"]:
            g["ids"].append(int(f["noticia_id"]))
        g["detalles"][f["detalle"]] += 1
    for (a, b, tipo), g in grupos.items():
        detalle = g["detalles"].most_common(1)[0][0]
        cur.execute("""INSERT INTO relacion (origen_id, destino_id, tipo, fuente, respaldo, estado, actualizada_en)
                       VALUES (%s, %s, %s, 'llm', %s, 'propuesta', %s)""",
                    (empresa(a), empresa(b), tipo, f"{detalle} [noticias:{','.join(map(str, g['ids']))}]", fin))
    return len(grupos), alianzas


if __name__ == "__main__":
    with psycopg.connect(DSN) as cx, cx.cursor() as cur:
        prop, conj, lista = cargar(cur)
        n_llm, n_alianzas = cargar_llm(cur)
        cx.commit()
    print(f"relaciones comerciales propuestas por el LLM (demostración): {n_llm} · alianzas omitidas: {n_alianzas}")
    print(f"relaciones de propiedad (demostración): {prop} · apariciones conjuntas: {conj} (≥ {UMBRAL} en {VENTANA_DIAS} días)")
    for (a, b), n in lista:
        print(f"  {a:11s} {b:11s} {n}")
