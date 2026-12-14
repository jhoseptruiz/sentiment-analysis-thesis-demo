// Módulos de la pantalla principal (por defecto) y widgets del catálogo (CU_17, plan Pro).
import { useEffect, useState } from "react";
import { api, type Clase, type Cuenta, type Ficha, type Noticia, type Notificacion, type Referencia, type Resumen, type Senal, type Serie } from "./api";
import { Grafico } from "./componentes/Grafico";
import { NOMBRE_CLASE, SIMBOLO, SIMBOLO_SENTIDO, fechaCorta, fechaHora, num, pct, sentido } from "./formato";

const dec = (v: number) => (v >= 1000 ? 0 : 2);
const tono = (v: number) => (sentido(v) === "pos" ? "up" : sentido(v) === "neg" ? "dn" : "");
export const PERIODOS = ["1S", "1M", "3M", "1A", "MAX"] as const;

/* ------------------------------------------------------------------ 1 · Gráfico y seguimiento */
interface PropsGrafico {
  cuenta: Cuenta | null; seguidos: Resumen[]; sel: string | null; setSel: (s: string) => void;
  periodo: string; setPeriodo: (p: string) => void; ficha: Ficha | null; serie: Serie | null; senal: Senal | null;
  tema: string; alternarSeguir: () => void;
}

export function ModuloGrafico(p: PropsGrafico) {
  const { cuenta, seguidos, sel, ficha, serie, senal } = p;
  return (
    <>
      <div className="fila-entre">
        <h2 className="h"><span className="n">1</span> Gráfico y seguimiento</h2>
        <div className="chips">
          {PERIODOS.map((x) => (
            <button key={x} className={`chip ${x === p.periodo ? "on" : ""}`} onClick={() => p.setPeriodo(x)}>
              {x === "MAX" ? (cuenta?.historial_dias ? "Todo 🔒" : "Todo") : x}
            </button>
          ))}
        </div>
      </div>
      <div className="seguidos">
        {seguidos.map((a) => (
          <button key={a.simbolo} className={`chip ${a.simbolo === sel ? "on" : ""}`} onClick={() => p.setSel(a.simbolo)}>{a.simbolo}</button>
        ))}
        <span className="sub">{seguidos.length} de {cuenta?.max_activos ?? "—"} activos seguidos</span>
      </div>
      {ficha && (
        <div className="ficha">
          <div>
            <span className="h grande">{ficha.simbolo}</span> <span className="sub nombre-activo">{ficha.nombre} · {ficha.sector}</span>
            <button className="btn chico" onClick={p.alternarSeguir}>{ficha.seguido ? "★ Siguiendo" : "☆ Seguir"}</button>
          </div>
          <div className="precio">
            <span className="num grande">{num(ficha.cierre, dec(ficha.cierre))}</span>
            {ficha.variacion !== null && <span className={`num ${ficha.variacion >= 0 ? "up" : "dn"}`}>{ficha.variacion >= 0 ? "▲" : "▼"} {pct(ficha.variacion)}</span>}
            <div className="sub fecha-cierre">cierre del {fechaCorta(ficha.fecha)}</div>
          </div>
        </div>
      )}
      <div className="leyenda sub"><span><b className="up">▲</b> noticia positiva</span><span><b className="dn">▼</b> negativa</span><span>● neutra</span><span className="ayuda">· pasa el cursor por una marca para ver sus titulares</span></div>
      {serie && <Grafico precios={serie.precios} marcas={serie.marcas} tema={p.tema} />}
      {senal && (
        <div className="franja">
          <div><div className="sub">Señal informativa</div><div className="num senal-valor">◆ {num(senal.valor, 2, true)}</div></div>
          <div className="sep" />
          <div className="sentim"><div className="sub">Sentimiento <span className="detalle">({senal.n_eventos} noticias, 3 jornadas)</span></div><div className={`num valor ${tono(senal.sentimiento)}`}>{SIMBOLO_SENTIDO[sentido(senal.sentimiento)]} {num(senal.sentimiento, 2, true)}</div></div>
          <div className="tecnico"><div className="sub">Cruce de medias</div><div className={`num valor ${tono(senal.tecnico)}`}>{SIMBOLO_SENTIDO[sentido(senal.tecnico)]} {num(senal.tecnico, 2, true)}</div></div>
          <div className="pesos"><div className="sub">Pesos</div><div className="num valor">{num(senal.w1, 1)} / {num(senal.w2, 1)}</div></div>
          <div className="aviso">{senal.aviso}</div>
        </div>
      )}
    </>
  );
}

/* ------------------------------------------------------------------ 2 · Noticias */
export function ModuloNoticias({ sel, setSel, recarga }: { sel: string | null; setSel: (s: string) => void; recarga: number }) {
  const [filtro, setFiltro] = useState<Clase | undefined>();
  const [noticias, setNoticias] = useState<Noticia[]>([]);
  useEffect(() => { api.noticias(filtro).then(setNoticias); }, [filtro, recarga]);
  return (
    <>
      <h2 className="h"><span className="n">2</span> Noticias en español</h2>
      <div className="chips filtros">
        {[undefined, "positiva", "negativa", "neutra"].map((c) => (
          <button key={c ?? "todas"} className={`chip ${filtro === c ? "on" : ""}`} onClick={() => setFiltro(c as Clase | undefined)}>
            {c ? `${SIMBOLO[c]} ${NOMBRE_CLASE[c]}s` : "Todas"}
          </button>
        ))}
      </div>
      <div className="news desliza">
        {noticias.map((n) => (
          <article key={`${n.id}-${n.simbolo}`} className={`ni ${n.simbolo === sel ? "sel" : ""}`} onClick={() => setSel(n.simbolo)}>
            <a className="t" href={n.url} target="_blank" rel="noreferrer" onClick={(e) => e.stopPropagation()}>{n.titulo}</a>
            <div className="meta"><span className="emp">{n.simbolo}</span><span className="corta">{n.fuente}</span><span>· {fechaHora(n.publicada_en)}</span></div>
            <div className="meta">
              <span className={`s ${n.clase.slice(0, 3)}`}>{SIMBOLO[n.clase]} {NOMBRE_CLASE[n.clase]} · {Math.round(n.confianza * 100)} %</span>
              {n.impacto && <span>impacto <b>{n.impacto}</b></span>}
            </div>
          </article>
        ))}
        {noticias.length === 0 && <div className="sub">Sin noticias para este filtro.</div>}
      </div>
    </>
  );
}

/* ------------------------------------------------------------------ 3 · Referencias (lista compacta por sección) */
const SECCION: Record<string, string> = { indice: "Índices", divisa: "Divisas", materia_prima: "Materias primas" };
const SIGLA: Record<string, string> = {
  IPSA: "IP", SP500: "SP", NASDAQ: "NQ", DOWJONES: "DJ", BOVESPA: "BV", USDCLP: "$", EURCLP: "€", UF: "UF", COBRE: "Cu", ORO: "Au", BRENT: "Br",
};
const CORTO: Record<string, string> = { IPSA: "ETF IPSA", USDCLP: "Dólar", EURCLP: "Euro", NASDAQ: "Nasdaq", UF: "UF", BRENT: "Brent" };
const decRef = (r: Referencia) => (r.unidad === "puntos" && r.valor > 1000 ? 0 : 2);
const unidadCorta = (r: Referencia) => (r.unidad === "puntos" ? "" : r.unidad === "CLP" ? " $" : ` ${r.unidad.replace("USD/", "US$/")}`);

function Fila({ sigla, grupo, nombre, codigo, valor, unidad = "", variacion, titulo, onClick }: {
  sigla: string; grupo: string; nombre: string; codigo: string; valor: string; unidad?: string; variacion: number; titulo?: string; onClick?: () => void;
}) {
  const sube = variacion >= 0;
  return (
    <div className={`rfila ${onClick ? "clic" : ""}`} title={titulo} onClick={onClick}>
      <span className={`rico g-${grupo}`}>{sigla}</span>
      <span className="rnom"><b>{nombre}</b> <span className="sub">{codigo}</span></span>
      <span className="rval num">{valor}{unidad && <span className="runi">{unidad}</span>}</span>
      <span className={`rvar num ${sube ? "up" : "dn"}`}>{sube ? "▲" : "▼"} {num(Math.abs(variacion), 2)}%</span>
    </div>
  );
}

export function ModuloReferencias({ refs, mercado, setSel }: { refs: Referencia[]; mercado: Resumen[]; setSel: (s: string) => void }) {
  const grupos = ["indice", "divisa", "materia_prima"].map((g) => [g, refs.filter((r) => r.grupo === g)] as const).filter(([, l]) => l.length);
  const orden = [...mercado].sort((a, b) => b.variacion - a.variacion);
  const movimientos: [string, Resumen[]][] = orden.length ? [["Mayores alzas del IPSA", orden.slice(0, 3)], ["Mayores bajas del IPSA", orden.slice(-3).reverse()]] : [];
  return (
    <>
      <h2 className="h"><span className="n">3</span> Referencias</h2>
      <div className="desliza refs">
        {grupos.map(([g, lista]) => (
          <section key={g} className="rsec">
            <div className="rtit">{SECCION[g]}</div>
            {lista.map((r) => (
              <Fila key={r.codigo} sigla={SIGLA[r.codigo] ?? r.codigo.slice(0, 2)} grupo={g} nombre={CORTO[r.codigo] ?? r.nombre} codigo={["IPSA", "UF"].includes(r.codigo) ? "" : r.codigo}
                valor={num(r.valor, decRef(r))} unidad={unidadCorta(r)} variacion={r.variacion} titulo={`${r.nombre} (${r.unidad}) · al ${fechaCorta(r.fecha)} · ${r.fuente}`} />
            ))}
          </section>
        ))}
        {movimientos.map(([t, lista]) => (
          <section key={t} className="rsec">
            <div className="rtit">{t}</div>
            {lista.map((a) => (
              <Fila key={a.simbolo} sigla={a.simbolo.slice(0, 2)} grupo="activo" nombre={a.simbolo} codigo="" valor={num(a.cierre, a.cierre >= 1000 ? 0 : 2)}
                variacion={a.variacion} titulo={`${a.nombre} · cierre del ${fechaCorta(a.fecha)}`} onClick={() => setSel(a.simbolo)} />
            ))}
          </section>
        ))}
        <div className="sub rpie">Valores al {refs[0] ? fechaCorta(refs[0].fecha) : "—"} · pasa el cursor por una fila para ver su fuente</div>
      </div>
    </>
  );
}

/* ------------------------------------------------------------------ widgets del catálogo */
export function WidgetCotizacion({ ficha }: { ficha: Ficha | null }) {
  if (!ficha) return null;
  const d = dec(ficha.cierre);
  const filas: [string, string][] = [
    ["Apertura", num(ficha.apertura, d)], ["Máximo", num(ficha.maximo, d)], ["Mínimo", num(ficha.minimo, d)],
    ["Volumen", num(ficha.volumen, 0)],
  ];
  return (
    <>
      <h2 className="h">Cotización · {ficha.simbolo}</h2>
      <div className="cot-precio">
        <span className="num grande">{num(ficha.cierre, d)}</span>
        {ficha.variacion !== null && <span className={`num ${ficha.variacion >= 0 ? "up" : "dn"}`}>{ficha.variacion >= 0 ? "▲" : "▼"} {pct(ficha.variacion)}</span>}
      </div>
      <dl className="cot">{filas.map(([k, v]) => <div key={k}><dt className="sub">{k}</dt><dd className="num">{v}</dd></div>)}</dl>
      <div className="sub">Jornada del {fechaCorta(ficha.fecha)} · sigue al activo seleccionado</div>
    </>
  );
}

export function WidgetSeguimiento({ seguidos, sel, setSel }: { seguidos: Resumen[]; sel: string | null; setSel: (s: string) => void }) {
  return (
    <>
      <h2 className="h">Lista de seguimiento</h2>
      <div className="desliza">
        <table className="tabla">
          <thead><tr><th>Activo</th><th className="col-cierre">Cierre</th><th>Día</th><th>Señal</th></tr></thead>
          <tbody>
            {seguidos.map((a) => (
              <tr key={a.simbolo} className={a.simbolo === sel ? "sel" : ""} onClick={() => setSel(a.simbolo)}>
                <td><b>{a.simbolo}</b></td>
                <td className="num col-cierre">{num(a.cierre, dec(a.cierre))}</td>
                <td className={`num ${a.variacion >= 0 ? "up" : "dn"}`}>{num(a.variacion, 2, true)} %</td>
                <td className="num senal-celda">{a.senal === null ? "—" : `◆ ${num(a.senal, 2, true)}`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

export function WidgetComparacion({ seguidos }: { seguidos: Resumen[] }) {
  const [periodo, setPeriodo] = useState("3M");
  const [rent, setRent] = useState<{ simbolo: string; r: number }[]>([]);
  const claves = seguidos.map((s) => s.simbolo).join(",");
  useEffect(() => {
    Promise.all(seguidos.map((s) => api.precios(s.simbolo, periodo).then((x) => {
      const p = x.precios;
      return { simbolo: s.simbolo, r: p.length > 1 ? (p[p.length - 1].cierre / p[0].cierre - 1) * 100 : 0 };
    }))).then((v) => setRent(v.sort((a, b) => b.r - a.r)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [claves, periodo]);
  const max = Math.max(1, ...rent.map((x) => Math.abs(x.r)));
  return (
    <>
      <div className="fila-entre">
        <h2 className="h">Comparación de activos</h2>
        <div className="chips">{["1M", "3M", "1A"].map((x) => <button key={x} className={`chip ${x === periodo ? "on" : ""}`} onClick={() => setPeriodo(x)}>{x}</button>)}</div>
      </div>
      <div className="sub">Rentabilidad del período de los activos seguidos</div>
      <div className="desliza barras">
        {rent.map((x) => (
          <div key={x.simbolo} className="barra-fila">
            <b>{x.simbolo}</b>
            <div className="barra-eje">
              <i className={x.r >= 0 ? "pos" : "neg"} style={{ width: `${(Math.abs(x.r) / max) * 50}%`, [x.r >= 0 ? "left" : "right"]: "50%" }} />
            </div>
            <span className={`num ${x.r >= 0 ? "up" : "dn"}`}>{x.r >= 0 ? "▲" : "▼"} {pct(x.r, 1)}</span>
          </div>
        ))}
      </div>
    </>
  );
}

export function WidgetMapaCalor({ mercado, setSel }: { mercado: Resumen[]; setSel: (s: string) => void }) {
  return (
    <>
      <h2 className="h">Mapa de calor del catálogo</h2>
      <div className="sub">Variación del día de los emisores del MSCI IPSA · pulsa uno para verlo</div>
      <div className="desliza calor">
        {mercado.map((a) => {
          const k = Math.min(1, Math.abs(a.variacion) / 3);
          const base = a.variacion >= 0 ? "var(--pos)" : "var(--neg)";
          return (
            <button key={a.simbolo} className="calor-celda" onClick={() => setSel(a.simbolo)} title={a.nombre}
              style={{ background: `color-mix(in srgb, ${base} ${Math.round(8 + k * 32)}%, var(--sf))` }}>
              <b>{a.simbolo}</b>
              <span className={`num ${a.variacion >= 0 ? "up" : "dn"}`}>{a.variacion >= 0 ? "▲" : "▼"} {pct(a.variacion, 1)}</span>
            </button>
          );
        })}
      </div>
    </>
  );
}

const MES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
export function WidgetMacro({ macro }: { macro: Referencia[] }) {
  const fmt = (r: Referencia) => (r.codigo === "UF" ? `$${num(r.valor, 2)}` : `${num(r.valor, 2, r.codigo === "IPC")} %`);
  const cuando = (r: Referencia) => (r.codigo === "IPC" ? `${MES[Number(r.fecha.slice(5, 7)) - 1]}-${r.fecha.slice(0, 4)} (mensual)` : `al ${fechaCorta(r.fecha)}`);
  return (
    <>
      <h2 className="h">Indicadores macroeconómicos</h2>
      <div className="desliza">
        {macro.map((r) => (
          <div key={r.codigo} className="macro">
            <div><b>{r.codigo === "TPM" ? "Tasa de política monetaria" : r.nombre}</b><div className="sub">{cuando(r)}</div></div>
            <div className="num ref-valor">{fmt(r)}</div>
          </div>
        ))}
        <div className="sub">Fuente: {macro[0]?.fuente ?? "—"}</div>
      </div>
    </>
  );
}

export function WidgetAlertas({ notifs, setSel }: { notifs: Notificacion[]; setSel: (s: string) => void }) {
  return (
    <>
      <h2 className="h">Alertas recientes</h2>
      <div className="desliza alertas">
        {notifs.map((n) => (
          <div key={n.id} className={`alerta ${n.leida ? "" : "nueva"}`} onClick={() => setSel(n.simbolo)}>
            <div className="meta"><span className="emp">{n.simbolo}</span><span>{fechaHora(n.fecha)}</span>{!n.leida && <span className="punto" aria-label="sin leer" />}</div>
            {n.condicion === "noticia"
              ? <div>{n.clase && <span className={`s ${n.clase.slice(0, 3)}`}>{SIMBOLO[n.clase]}</span>} {n.titulo}</div>
              : <div>La señal cambió de signo: <b className="num" style={{ color: "var(--sn)" }}>◆ {num(n.senal ?? 0, 2, true)}</b></div>}
          </div>
        ))}
        {notifs.length === 0 && <div className="sub">Sin notificaciones.</div>}
      </div>
    </>
  );
}
