# -*- coding: utf-8 -*-
"""Prepara la cuenta de demostración en plan Pro: indicadores macroeconómicos, alertas y sus notificaciones.

Las notificaciones se generan desde los datos reales con la regla del proceso de alertas (CU_18):
- alerta 'noticia': una notificación por cada noticia relevante nueva del activo;
- alerta 'cambio_signo': una notificación cada vez que la señal por defecto del activo cambia de signo.
Indicadores UF, IPC y TPM: API pública mindicador.cl (fuente: Banco Central y CMF), hasta la fecha de corte.

Uso: .venv/bin/python carga/demo.py   (base en 127.0.0.1:55432)
"""
import json
import os
import urllib.request

import psycopg

DSN = os.environ.get("DATABASE_URL", "postgresql://plataforma:plataforma@127.0.0.1:55432/plataforma")
CORTE = "2026-11-19"
ALERTAS = [("SQM-B", "noticia"), ("FALABELLA", "cambio_signo"), ("LTM", "noticia"), ("COPEC", "cambio_signo")]


def mindicador(codigo, anios=(2025, 2026)):
    vals = []
    for a in anios:
        with urllib.request.urlopen(f"https://mindicador.cl/api/{codigo}/{a}", timeout=30) as r:
            vals += [(s["fecha"][:10], float(s["valor"])) for s in json.load(r)["serie"]]
    return sorted({f: v for f, v in vals if f <= CORTE}.items())


def preparar(cur):
    cur.execute("UPDATE usuario SET plan_id = (SELECT id FROM plan WHERE nombre = 'Pro') WHERE correo = 'demo@ejemplo.cl' RETURNING id")
    uid = cur.fetchone()[0]
    # indicadores macroeconómicos (referencias fuera del panel)
    cur.execute("UPDATE referencia SET fuente = 'mindicador.cl (Banco Central y CMF)' WHERE codigo IN ('UF', 'IPC', 'TPM')")
    for cod, api in (("UF", "uf"), ("IPC", "ipc"), ("TPM", "tpm")):
        cur.execute("SELECT id FROM referencia WHERE codigo = %s", (cod,))
        rid = cur.fetchone()[0]
        cur.execute("DELETE FROM valor_referencia WHERE referencia_id = %s", (rid,))
        cur.executemany("INSERT INTO valor_referencia (referencia_id, fecha, valor) VALUES (%s, %s, %s)", [(rid, f, v) for f, v in mindicador(api)])
    # alertas y notificaciones del último mes
    cur.execute("DELETE FROM alerta WHERE usuario_id = %s", (uid,))
    for sim, cond in ALERTAS:
        cur.execute("""INSERT INTO alerta (usuario_id, activo_id, condicion, creada_en)
                       SELECT %s, id, %s, '2026-10-15' FROM activo WHERE simbolo = %s RETURNING id, activo_id""", (uid, cond, sim))
        aid, act = cur.fetchone()
        if cond == "noticia":
            cur.execute("""INSERT INTO notificacion (alerta_id, noticia_id, fecha, leida)
                           SELECT %s, n.id, n.publicada_en, n.publicada_en < '2026-11-17'
                           FROM noticia_activo na JOIN noticia n ON n.id = na.noticia_id
                           WHERE na.activo_id = %s AND na.clase <> 'no_relevante' AND n.publicada_en >= '2026-10-15'""", (aid, act))
        else:
            cur.execute("""INSERT INTO notificacion (alerta_id, senal_id, fecha, leida)
                           SELECT %s, id, fecha + time '18:45', fecha < '2026-11-17' FROM (
                               SELECT id, fecha, valor, lag(valor) OVER (ORDER BY fecha) AS previo
                               FROM senal WHERE activo_id = %s AND usuario_id IS NULL) s
                           WHERE fecha >= '2026-10-15' AND sign(valor) <> sign(previo)""", (aid, act))
    cur.execute("SELECT count(*) FROM notificacion n JOIN alerta a ON a.id = n.alerta_id WHERE a.usuario_id = %s", (uid,))
    return cur.fetchone()[0]


if __name__ == "__main__":
    with psycopg.connect(DSN) as cx, cx.cursor() as cur:
        print("notificaciones:", preparar(cur))
        cx.commit()
