# -*- coding: utf-8 -*-
"""API del prototipo: los servicios de la Sección 6.1 que usan la pantalla principal (CU_08, CU_10, CU_11, CU_13, CU_15),
la página de noticias (CU_09, CU_10) y el mapa de relaciones (CU_14).

Prototipo: no hay autenticación; todas las solicitudes actúan como el usuario de demostración (plan Normal).
El control de acceso por plan sí se aplica en el servidor (RNF-02): p. ej., el historial visible y el límite de activos.
"""
import json
import re
import os
import threading
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import psycopg
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel

from . import senal as S
from .alias import nombrados

DSN = os.environ.get("DATABASE_URL", "postgresql://plataforma:plataforma@127.0.0.1:55432/plataforma")
USUARIO_DEMO = "demo@ejemplo.cl"
PERIODOS = {"1S": 7, "1M": 31, "3M": 92, "1A": 365, "MAX": None}

app = FastAPI(title="Plataforma de información financiera — prototipo", version="0.1.0",
              docs_url="/api/docs", openapi_url="/api/openapi.json")


def q(sql, params=(), uno=False):
    with psycopg.connect(DSN, row_factory=dict_row) as cx, cx.cursor() as cur:
        cur.execute(sql, params)
        if cur.description is None:
            return None
        return cur.fetchone() if uno else cur.fetchall()


def cuenta():
    u = q("""SELECT u.id, u.nombre, u.correo, p.nombre AS plan, p.max_activos, p.historial_dias, p.configurar_senal,
                    p.comportamiento_historico, p.personalizar_pantalla, p.alertas, p.mapa_relaciones
             FROM usuario u JOIN plan p ON p.id = u.plan_id WHERE u.correo = %s""", (USUARIO_DEMO,), uno=True)
    if not u:
        raise HTTPException(500, "No existe el usuario de demostración")
    return u


def activo(simbolo):
    a = q("SELECT id, simbolo, nombre, sector FROM activo WHERE simbolo = %s AND vigente", (simbolo.upper(),), uno=True)
    if not a:
        raise HTTPException(404, f"No existe el activo {simbolo}")
    return a


def prohibido(mensaje, plan):
    return JSONResponse(status_code=403, content={"detail": mensaje, "plan_requerido": plan})


# ---------------------------------------------------------------- cuenta
@app.get("/api/v1/cuenta")
def get_cuenta():
    u = cuenta()
    return {**u, "historial_dias": u["historial_dias"]}


# ---------------------------------------------------------------- mercado
@app.get("/api/v1/activos")
def get_activos(q_: str = Query("", alias="q"), limite: int = 10):
    u = cuenta()
    patron = f"%{q_.strip()}%"
    filas = q("""SELECT a.simbolo, a.nombre, a.sector, (s.usuario_id IS NOT NULL) AS seguido
                 FROM activo a LEFT JOIN seguimiento s ON s.activo_id = a.id AND s.usuario_id = %s
                 WHERE a.vigente AND (a.simbolo ILIKE %s OR translate(lower(a.nombre), 'áéíóúñ', 'aeioun') ILIKE translate(lower(%s), 'áéíóúñ', 'aeioun'))
                 ORDER BY (a.simbolo ILIKE %s) DESC, a.simbolo LIMIT %s""",
              (u["id"], patron, patron, f"{q_.strip()}%", limite))
    return filas


RESUMEN_SQL = """
    WITH ult AS (SELECT activo_id, fecha, cierre::float, row_number() OVER (PARTITION BY activo_id ORDER BY fecha DESC) AS k
                 FROM precio_diario),
         sen AS (SELECT DISTINCT ON (activo_id) activo_id, valor::float AS senal FROM senal
                 WHERE usuario_id IS NULL ORDER BY activo_id, fecha DESC)
    SELECT a.simbolo, a.nombre, a.sector, u1.cierre, u1.fecha, (u1.cierre / u2.cierre - 1) * 100 AS variacion, sen.senal
    FROM activo a JOIN ult u1 ON u1.activo_id = a.id AND u1.k = 1 JOIN ult u2 ON u2.activo_id = a.id AND u2.k = 2
    LEFT JOIN sen ON sen.activo_id = a.id"""


@app.get("/api/v1/mercado")
def get_mercado():
    """Resumen del catálogo: cierre, variación del día y señal de cada activo (CU_07; widget mapa de calor)."""
    return q(RESUMEN_SQL + " WHERE a.vigente ORDER BY a.simbolo")


@app.get("/api/v1/activos/{simbolo}")
def get_activo(simbolo: str):
    a = activo(simbolo)
    u = cuenta()
    ult = q("""SELECT fecha, cierre, apertura::float, maximo::float, minimo::float, volumen
               FROM precio_diario WHERE activo_id = %s ORDER BY fecha DESC LIMIT 2""", (a["id"],))
    seg = q("SELECT 1 FROM seguimiento WHERE usuario_id = %s AND activo_id = %s", (u["id"], a["id"]))
    var = float(ult[0]["cierre"] / ult[1]["cierre"] - 1) * 100 if len(ult) == 2 else None
    return {**{k: a[k] for k in ("simbolo", "nombre", "sector")}, "seguido": bool(seg),
            "cierre": float(ult[0]["cierre"]) if ult else None, "fecha": ult[0]["fecha"] if ult else None, "variacion": var,
            "apertura": ult[0]["apertura"] if ult else None, "maximo": ult[0]["maximo"] if ult else None,
            "minimo": ult[0]["minimo"] if ult else None, "volumen": ult[0]["volumen"] if ult else None}


@app.get("/api/v1/activos/{simbolo}/precios")
def get_precios(simbolo: str, periodo: str = "1M"):
    a = activo(simbolo)
    u = cuenta()
    if periodo not in PERIODOS:
        raise HTTPException(422, "Período no válido")
    dias = PERIODOS[periodo]
    if u["historial_dias"] is not None and (dias is None or dias > u["historial_dias"]):
        return prohibido(f"El plan {u['plan']} muestra hasta {u['historial_dias']} días de historial.", "Pro")
    fin = q("SELECT max(fecha) AS f FROM precio_diario WHERE activo_id = %s", (a["id"],), uno=True)["f"]
    desde = fin - timedelta(days=dias) if dias else date(1900, 1, 1)
    precios = q("""SELECT fecha, apertura::float, maximo::float, minimo::float, cierre::float, volumen
                   FROM precio_diario WHERE activo_id = %s AND fecha > %s ORDER BY fecha""", (a["id"], desde))
    marcas = q("""SELECT na.jornada AS fecha, na.clase, n.titulo, f.nombre AS fuente
                  FROM noticia_activo na JOIN noticia n ON n.id = na.noticia_id JOIN fuente f ON f.id = n.fuente_id
                  WHERE na.activo_id = %s AND na.jornada > %s AND na.clase <> 'no_relevante'
                  ORDER BY na.jornada, n.publicada_en""", (a["id"], desde))
    por_dia = {}
    for m in marcas:
        d = por_dia.setdefault(m["fecha"], {"fecha": m["fecha"], "conteo": {"positiva": 0, "neutra": 0, "negativa": 0}, "titulares": []})
        d["conteo"][m["clase"]] += 1
        if len(d["titulares"]) < 4:
            d["titulares"].append({"titulo": m["titulo"], "clase": m["clase"], "fuente": m["fuente"]})
    for d in por_dia.values():  # clase de la marca: la que más se repite; si empatan positivas y negativas, neutra
        c = d["conteo"]
        d["clase"] = "neutra" if c["positiva"] == c["negativa"] else max(c, key=c.get)
    return {"simbolo": a["simbolo"], "periodo": periodo, "precios": precios, "marcas": list(por_dia.values())}


GRUPOS = ("indice", "divisa", "materia_prima", "macro")


@app.get("/api/v1/referencias")
def get_referencias(panel: bool = True, codigos: str | None = None):
    """Panel de referencias (IS_06), agrupado por índice, divisa y materia prima; o las referencias pedidas por código."""
    if codigos:
        lista = [c.strip().upper() for c in codigos.split(",") if c.strip()]
        refs = q("SELECT id, codigo, nombre, unidad, grupo, fuente FROM referencia WHERE codigo = ANY(%s) ORDER BY id", (lista,))
    else:
        refs = q("""SELECT id, codigo, nombre, unidad, grupo, fuente FROM referencia WHERE panel = %s
                    ORDER BY array_position(%s::text[], grupo), id""", (panel, list(GRUPOS)))
    out = []
    for r in refs:
        v = q("SELECT fecha, valor::float FROM valor_referencia WHERE referencia_id = %s ORDER BY fecha DESC LIMIT 30", (r["id"],))[::-1]
        if len(v) < 2:
            continue
        out.append({**r, "valor": v[-1]["valor"], "fecha": v[-1]["fecha"], "variacion": (v[-1]["valor"] / v[-2]["valor"] - 1) * 100,
                    "serie": [x["valor"] for x in v]})
    return out


# ---------------------------------------------------------------- noticias y señal
_IMPACTO: dict = {}


def impacto(activo_id: int, clase: str, jornada) -> str | None:
    """Impacto (alto/medio/bajo) de una noticia de esa clase en ese activo; ver senal.impacto."""
    if clase == "no_relevante":
        return None
    k = (activo_id, clase)
    if k not in _IMPACTO:
        pr = q("SELECT fecha, cierre::float FROM precio_diario WHERE activo_id = %s ORDER BY fecha", (activo_id,))
        s_ = pd.Series([p["cierre"] for p in pr], index=pd.to_datetime([p["fecha"] for p in pr]))
        ret = s_.pct_change()[s_.index.to_series().diff().dt.days <= 5]  # sin saltos sobre vacíos de datos
        dias = {pd.Timestamp(d["jornada"]) for d in q("SELECT DISTINCT jornada FROM noticia_activo WHERE activo_id = %s AND clase = %s", k)}
        _IMPACTO[k] = (ret, dias)
    ret, dias = _IMPACTO[k]
    return S.impacto(ret, dias, pd.Timestamp(jornada))


def filtro_historial(u, par):
    # el historial se cuenta desde el último dato cargado (en operación coincide con hoy)
    par.append(u["historial_dias"])
    return "n.publicada_en > (SELECT max(publicada_en) FROM noticia) - make_interval(days => %s)"


@app.get("/api/v1/noticias")
def get_noticias(activo_: str | None = Query(None, alias="activo"), seguidos: bool = True, clase: str | None = None,
                 sector: str | None = None, texto: str | None = None, limite: int = Query(30, le=100), desde: int = 0):
    """Feed de noticias relevantes (CU_10), filtrado por activo, activos seguidos, sentimiento, sector y texto."""
    u = cuenta()
    cond, par = ["na.clase <> 'no_relevante'"], []
    if activo_:
        cond.append("a.simbolo = %s"); par.append(activo_.upper())
    elif seguidos:
        cond.append("a.id IN (SELECT activo_id FROM seguimiento WHERE usuario_id = %s)"); par.append(u["id"])
    if clase in ("positiva", "negativa", "neutra"):
        cond.append("na.clase = %s"); par.append(clase)
    if sector:
        cond.append("a.sector = %s"); par.append(sector)
    if texto and texto.strip():
        cond.append("translate(lower(n.titulo), 'áéíóúñ', 'aeioun') LIKE translate(lower(%s), 'áéíóúñ', 'aeioun')"); par.append(f"%{texto.strip()}%")
    if u["historial_dias"]:
        cond.append(filtro_historial(u, par))
    filas = q(f"""SELECT n.id, n.titulo, n.url, n.publicada_en, f.nombre AS fuente, a.simbolo, a.nombre AS empresa, a.sector,
                         na.activo_id, na.jornada, na.clase, na.probabilidad::float AS confianza
                  FROM noticia_activo na JOIN noticia n ON n.id = na.noticia_id JOIN fuente f ON f.id = n.fuente_id
                  JOIN activo a ON a.id = na.activo_id
                  WHERE {' AND '.join(cond)} ORDER BY n.publicada_en DESC, n.id DESC LIMIT %s OFFSET %s""", (*par, limite, desde))
    for f in filas:
        f["impacto"] = impacto(f.pop("activo_id"), f["clase"], f["jornada"])
    return filas


@app.get("/api/v1/noticias/{id_}")
def get_noticia(id_: int):
    """Detalle de una noticia con todos sus activos vinculados y su clasificación en cada uno (CU_09, IS_02)."""
    u = cuenta()
    n = q("""SELECT n.id, n.titulo, n.url, n.publicada_en, f.nombre AS fuente
             FROM noticia n JOIN fuente f ON f.id = n.fuente_id WHERE n.id = %s""", (id_,), uno=True)
    if not n:
        raise HTTPException(404, "No existe la noticia")
    vinc = q("""SELECT a.id AS activo_id, a.simbolo, a.nombre, a.sector, na.jornada, na.clase, na.probabilidad::float AS confianza,
                       m.nombre AS modelo, m.version
                FROM noticia_activo na JOIN activo a ON a.id = na.activo_id LEFT JOIN modelo m ON m.id = na.modelo_id
                WHERE na.noticia_id = %s ORDER BY (na.clase = 'no_relevante'), a.simbolo""", (id_,))
    for v in vinc:
        v["impacto"] = impacto(v.pop("activo_id"), v["clase"], v["jornada"])
    # otras empresas del catálogo que el titular nombra (vinculación por alias, RF-20)
    vinculados = {v["simbolo"] for v in vinc}
    mencionadas = sorted(nombrados(n["titulo"], alias_catalogo()) - vinculados)
    otras = []
    if vinc:
        par = [vinc[0]["simbolo"], id_]
        extra = f" AND {filtro_historial(u, par)}" if u["historial_dias"] else ""
        otras = q(f"""SELECT n.id, n.titulo, n.publicada_en, f.nombre AS fuente, na.clase
                      FROM noticia_activo na JOIN noticia n ON n.id = na.noticia_id JOIN fuente f ON f.id = n.fuente_id
                      JOIN activo a ON a.id = na.activo_id
                      WHERE a.simbolo = %s AND n.id <> %s AND na.clase <> 'no_relevante'{extra}
                      ORDER BY n.publicada_en DESC LIMIT 5""", par)
    return {**n, "activos": vinc, "mencionadas": mencionadas, "otras": otras}


@app.get("/api/v1/activos/{simbolo}/senal")
def get_senal(simbolo: str):
    a = activo(simbolo)
    s = q("""SELECT fecha, indicador, w1::float, sentimiento::float, tecnico::float, valor::float, n_eventos
             FROM senal WHERE activo_id = %s AND usuario_id IS NULL ORDER BY fecha DESC LIMIT 1""", (a["id"],), uno=True)
    if not s:
        raise HTTPException(404, "Sin señal para el activo")
    return {"simbolo": a["simbolo"], **s, "w2": round(1 - s["w1"], 2),
            "aviso": "Información, no recomendación de inversión."}


# ---------------------------------------------------------------- mapa de relaciones (CU_14, plan Pro)
# Cachés en memoria (los datos del prototipo no cambian). FastAPI atiende en paralelo: se llenan una sola vez, con candado.
_CACHE: dict = {}
_CANDADO = threading.Lock()


def alias_catalogo() -> dict[str, list[str]]:
    with _CANDADO:
        if "alias" not in _CACHE:
            al: dict[str, list[str]] = {}
            for r in q("SELECT a.simbolo, al.texto FROM alias al JOIN activo a ON a.id = al.activo_id"):
                al.setdefault(r["simbolo"], []).append(r["texto"])
            _CACHE["alias"] = al
        return _CACHE["alias"]


def titulares_por_par():
    """Titulares de los últimos 365 días con las empresas que nombra cada uno (respaldo de las apariciones conjuntas)."""
    al = alias_catalogo()
    with _CANDADO:
        if "titulares" not in _CACHE:
            lista = []
            for r in q("""SELECT n.id, n.titulo, n.publicada_en, f.nombre AS fuente FROM noticia n JOIN fuente f ON f.id = n.fuente_id
                          WHERE n.publicada_en > (SELECT max(publicada_en) FROM noticia) - interval '365 days'
                          ORDER BY n.publicada_en DESC"""):
                e = nombrados(r["titulo"], al)
                if len(e) > 1:
                    lista.append({**r, "empresas": e})
            _CACHE["titulares"] = lista
        return _CACHE["titulares"]


def retornos_catalogo() -> pd.DataFrame:
    """Retornos diarios de todos los activos (columnas = símbolo), sin saltos sobre vacíos de datos."""
    with _CANDADO:
        if "retornos" not in _CACHE:
            pr = pd.DataFrame(q("""SELECT a.simbolo, p.fecha, p.cierre::float AS cierre
                                   FROM precio_diario p JOIN activo a ON a.id = p.activo_id"""))
            cols = {}
            for sim, g in pr.groupby("simbolo"):
                s_ = g.set_index(pd.to_datetime(g["fecha"]))["cierre"].sort_index()
                cols[sim] = s_.pct_change()[s_.index.to_series().diff().dt.days <= 5]
            _CACHE["retornos"] = pd.DataFrame(cols).sort_index()
        return _CACHE["retornos"]


def correlacion(a: str, b: str, jornadas: int = 250, minimo: int = 60) -> float | None:
    """Correlación de los retornos diarios de dos activos en sus últimas jornadas comunes (estadística descriptiva)."""
    r = retornos_catalogo()
    if a == b or a not in r or b not in r:
        return None
    par = r[[a, b]].dropna().iloc[-jornadas:]
    return round(float(par[a].corr(par[b])), 2) if len(par) >= minimo else None


def resumen_activos() -> dict[str, dict]:
    """Cierre, variación del día, señal y sentimiento vigentes de cada activo del catálogo."""
    filas = q(RESUMEN_SQL + " WHERE a.vigente")
    sen = {r["simbolo"]: r for r in q("""SELECT DISTINCT ON (s.activo_id) a.simbolo, s.sentimiento::float, s.n_eventos
                                          FROM senal s JOIN activo a ON a.id = s.activo_id
                                          WHERE s.usuario_id IS NULL ORDER BY s.activo_id, s.fecha DESC""")}
    return {f["simbolo"]: {"cierre": f["cierre"], "fecha": f["fecha"], "variacion": f["variacion"], "senal": f["senal"],
                           "sentimiento": sen.get(f["simbolo"], {}).get("sentimiento"),
                           "n_eventos": sen.get(f["simbolo"], {}).get("n_eventos")} for f in filas}


def tono(ids: list[int], simbolos: tuple[str, str]) -> dict:
    """Sentimiento de las noticias compartidas: para cada noticia, la clase del par con el activo central;
    si no está vinculada a él, la del otro; si a ninguno, la de su vínculo."""
    if not ids:
        return {"positiva": 0, "negativa": 0, "neutra": 0, "no_relevante": 0}
    filas = q("""SELECT na.noticia_id, a.simbolo, na.clase FROM noticia_activo na JOIN activo a ON a.id = na.activo_id
                 WHERE na.noticia_id = ANY(%s)""", (ids,))
    por = {}
    for f in filas:
        por.setdefault(f["noticia_id"], {})[f["simbolo"]] = f["clase"]
    out = {"positiva": 0, "negativa": 0, "neutra": 0, "no_relevante": 0}
    for i in ids:
        c = por.get(i, {})
        clase = c.get(simbolos[0]) or c.get(simbolos[1]) or next(iter(c.values()), None)
        if clase:
            out[clase] += 1
    return out


RESPALDO_IDS = re.compile(r"\s*\[noticias:([\d,]+)\]\s*$")

# rol de la otra empresa respecto del activo central, según el tipo y la dirección de la relación
def rol_de(r: dict, cid: int) -> str:
    sale = r["origen_id"] == cid  # el activo central es el origen
    return {"proveedor": "cliente" if sale else "proveedor", "cliente": "proveedor" if sale else "cliente",
            "controlador": "filial" if sale else "controlador", "filial": "controlador" if sale else "filial",
            "grupo_economico": "grupo", "competidor": "competidor", "aparicion_conjunta": "conjunta"}.get(r["tipo"], r["tipo"])


@app.get("/api/v1/activos/{simbolo}/relaciones")
def get_relaciones(simbolo: str):
    """Mapa de relaciones de un activo (IS_12), por rol: proveedores, clientes, competencia y propiedad. Incluye las
    relaciones publicadas y las propuestas por el LLM desde las noticias (RF-31), marcadas como propuestas. Cada empresa
    del catálogo trae su cotización, señal y la correlación de sus retornos con el activo; cada relación, sus titulares
    de respaldo; y las apariciones conjuntas, el tono de las noticias compartidas."""
    u = cuenta()
    if not u["mapa_relaciones"]:
        return prohibido(f"El plan {u['plan']} no incluye el mapa de relaciones.", "Pro")
    a = activo(simbolo)
    centro = q("SELECT id FROM empresa WHERE activo_id = %s", (a["id"],), uno=True)
    if not centro:
        raise HTTPException(404, "El activo no tiene empresa en el mapa")
    cid = centro["id"]
    rels = q("""SELECT id, origen_id, destino_id, tipo, fuente, respaldo, estado, actualizada_en FROM relacion
                WHERE estado IN ('publicada', 'propuesta') AND %s IN (origen_id, destino_id)""", (cid,))
    emp = {e["id"]: e for e in q("""SELECT e.id, e.nombre, a.simbolo, a.sector FROM empresa e
                                    LEFT JOIN activo a ON a.id = e.activo_id""")}
    datos = resumen_activos()

    def ficha(e):
        return {**e, **(datos.get(e["simbolo"], {}) if e["simbolo"] else {}),
                "correlacion": correlacion(a["simbolo"], e["simbolo"]) if e["simbolo"] else None}

    # titulares de respaldo de las relaciones leídas en noticias
    ids = {}
    for r in rels:
        m = RESPALDO_IDS.search(r["respaldo"] or "")
        if m:
            ids[r["id"]] = [int(x) for x in m.group(1).split(",")]
            r["respaldo"] = RESPALDO_IDS.sub("", r["respaldo"])
    todos = sorted({i for l in ids.values() for i in l})
    tit = {t["id"]: t for t in q("""SELECT n.id, n.titulo, n.publicada_en, f.nombre AS fuente FROM noticia n
                                    JOIN fuente f ON f.id = n.fuente_id WHERE n.id = ANY(%s)""", (todos,))} if todos else {}

    vinc: dict[int, dict] = {}
    for r in rels:
        otro = r["destino_id"] if r["origen_id"] == cid else r["origen_id"]
        v = vinc.setdefault(otro, {"empresa": ficha(emp[otro]), "relaciones": []})
        r["rol"] = rol_de(r, cid)
        if r["tipo"] == "aparicion_conjunta":
            par = (a["simbolo"], emp[otro]["simbolo"])
            ej = [t for t in titulares_por_par() if set(par) <= t["empresas"]]
            r["noticias"] = len(ej)
            r["titulares"] = [{k: t[k] for k in ("id", "titulo", "publicada_en", "fuente")} for t in ej[:6]]
            r["ultima"] = ej[0]["publicada_en"] if ej else None
            r["tono"] = tono([t["id"] for t in ej], par)
        elif r["id"] in ids:
            ts = sorted((tit[i] for i in ids[r["id"]] if i in tit), key=lambda t: t["publicada_en"], reverse=True)
            r["noticias"] = len(ts)
            r["titulares"] = ts[:6]
            r["ultima"] = ts[0]["publicada_en"] if ts else None
        v["relaciones"].append(r)
    # pares del sector (catálogo): se muestran en la competencia aunque ninguna noticia los relacione
    for e in emp.values():
        if e["simbolo"] and e["sector"] == a["sector"] and e["id"] != cid:
            vinc.setdefault(e["id"], {"empresa": ficha(e), "relaciones": []})
    solo_conjunta = 0
    for v in vinc.values():
        roles = {r["rol"] for r in v["relaciones"]}
        v["mismo_sector"] = bool(v["empresa"]["sector"] and v["empresa"]["sector"] == a["sector"])
        v["grupo"] = ("proveedores" if "proveedor" in roles else "clientes" if "cliente" in roles else
                      "propiedad" if roles & {"controlador", "filial", "grupo"} else
                      "competencia" if "competidor" in roles or v["mismo_sector"] else None)
        if v["grupo"] is None:
            solo_conjunta += 1
    return {"centro": ficha(emp[cid]), "vinculos": [v for v in vinc.values() if v["grupo"]],
            "parametros": {"ventana_dias": 365, "umbral": 3, "jornadas_correlacion": 250, "solo_conjunta": solo_conjunta}}


# ---------------------------------------------------------------- personalización
class Seguir(BaseModel):
    simbolo: str


@app.get("/api/v1/seguimiento")
def get_seguimiento():
    u = cuenta()
    return q(f"""SELECT r.* FROM ({RESUMEN_SQL}) r JOIN activo a ON a.simbolo = r.simbolo
                 JOIN seguimiento s ON s.activo_id = a.id AND s.usuario_id = %s ORDER BY s.desde, r.simbolo""", (u["id"],))


@app.post("/api/v1/seguimiento", status_code=201)
def post_seguimiento(body: Seguir):
    u = cuenta()
    a = activo(body.simbolo)
    n = q("SELECT count(*) AS n FROM seguimiento WHERE usuario_id = %s", (u["id"],), uno=True)["n"]
    if n >= u["max_activos"]:
        return prohibido(f"El plan {u['plan']} permite seguir hasta {u['max_activos']} activos.", "Pro")
    q("INSERT INTO seguimiento (usuario_id, activo_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", (u["id"], a["id"]))
    return {"simbolo": a["simbolo"], "seguido": True}


@app.delete("/api/v1/seguimiento/{simbolo}")
def delete_seguimiento(simbolo: str):
    u = cuenta()
    a = activo(simbolo)
    q("DELETE FROM seguimiento WHERE usuario_id = %s AND activo_id = %s", (u["id"], a["id"]))
    return {"simbolo": a["simbolo"], "seguido": False}


# Disposición por defecto (bosquejo): tres módulos en una grilla de 12 columnas.
POR_DEFECTO = [
    {"i": "grafico", "x": 0, "y": 0, "w": 6, "h": 19},
    {"i": "noticias", "x": 6, "y": 0, "w": 3, "h": 19},
    {"i": "referencias", "x": 9, "y": 0, "w": 3, "h": 19},
]


FILAS = 19  # alto de la grilla: la página no se desplaza
# Tamaño mínimo (columnas, filas) de cada recuadro; la interfaz usa los mismos valores.
MINIMO = {"grafico": (4, 11), "noticias": (2, 8), "referencias": (2, 8), "cotizacion": (2, 7), "seguimiento": (3, 7),
          "comparacion": (3, 7), "mapa_calor": (3, 7), "macro": (2, 7), "alertas": (2, 7)}


class Casilla(BaseModel):
    i: str
    x: int
    y: int
    w: int
    h: int


class Disposicion(BaseModel):
    distribucion: list[Casilla]


@app.get("/api/v1/widgets")
def get_widgets():
    u = cuenta()
    if not u["personalizar_pantalla"]:
        return prohibido(f"El plan {u['plan']} no permite personalizar la pantalla principal.", "Pro")
    return q("SELECT codigo, nombre, por_defecto FROM widget ORDER BY por_defecto DESC, nombre")


@app.get("/api/v1/pantalla")
def get_pantalla():
    u = cuenta()
    p = q("SELECT distribucion FROM disposicion_pantalla WHERE usuario_id = %s", (u["id"],), uno=True)
    if p and u["personalizar_pantalla"]:
        return {"personalizada": True, "distribucion": p["distribucion"]}
    return {"personalizada": False, "distribucion": POR_DEFECTO}


@app.put("/api/v1/pantalla")
def put_pantalla(body: Disposicion):
    u = cuenta()
    if not u["personalizar_pantalla"]:
        return prohibido(f"El plan {u['plan']} no permite personalizar la pantalla principal.", "Pro")
    validos = {w["codigo"] for w in q("SELECT codigo FROM widget")}
    codigos = [c.i for c in body.distribucion]
    if not codigos or len(set(codigos)) != len(codigos) or not set(codigos) <= validos:
        raise HTTPException(422, "La disposición tiene widgets repetidos o desconocidos.")
    if any(c.x < 0 or c.y < 0 or c.x + c.w > 12 or c.y + c.h > FILAS for c in body.distribucion):
        raise HTTPException(422, "La disposición no cabe en la pantalla.")
    chicos = [c.i for c in body.distribucion if c.w < MINIMO.get(c.i, (2, 6))[0] or c.h < MINIMO.get(c.i, (2, 6))[1]]
    if chicos:
        raise HTTPException(422, f"Recuadros bajo su tamaño mínimo: {', '.join(chicos)}.")
    datos = json.dumps([c.model_dump() for c in body.distribucion])
    q("""INSERT INTO disposicion_pantalla (usuario_id, distribucion) VALUES (%s, %s::jsonb)
         ON CONFLICT (usuario_id) DO UPDATE SET distribucion = EXCLUDED.distribucion, actualizada_en = now()""", (u["id"], datos))
    return {"personalizada": True, "distribucion": body.distribucion}


@app.delete("/api/v1/pantalla")
def delete_pantalla():
    u = cuenta()
    q("DELETE FROM disposicion_pantalla WHERE usuario_id = %s", (u["id"],))
    return {"personalizada": False, "distribucion": POR_DEFECTO}


@app.get("/api/v1/notificaciones")
def get_notificaciones(limite: int = 12):
    u = cuenta()
    if not u["alertas"]:
        return prohibido(f"El plan {u['plan']} no incluye alertas.", "Pro")
    return q("""SELECT n.id, n.fecha, n.leida, al.condicion, a.simbolo,
                       no.titulo, na.clase, s.valor::float AS senal
                FROM notificacion n JOIN alerta al ON al.id = n.alerta_id JOIN activo a ON a.id = al.activo_id
                LEFT JOIN noticia no ON no.id = n.noticia_id
                LEFT JOIN noticia_activo na ON na.noticia_id = n.noticia_id AND na.activo_id = al.activo_id
                LEFT JOIN senal s ON s.id = n.senal_id
                WHERE al.usuario_id = %s ORDER BY n.fecha DESC LIMIT %s""", (u["id"], limite))


# ---------------------------------------------------------------- interfaz compilada
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.exists():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="web")
