// Mapa de relaciones entre empresas (CU_14, plan Pro), al estilo de una cadena de valor: proveedores a la izquierda
// (a dónde se va la plata), clientes a la derecha (de dónde entra), competencia abajo y propiedad arriba, unidos al
// activo central por un nodo de cada grupo. Las relaciones comerciales vienen de los titulares (propuestas del LLM,
// RF-31); cada tarjeta trae además datos reales del activo: cotización, señal y correlación de retornos.
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { api, ErrorPlan, type Empresa, type Mapa, type Relacion, type Resumen, type Rol, type Tono, type Vinculo } from "../api";
import { fechaCorta, num, pct } from "../formato";

type Grupo = Vinculo["grupo"];
type Color = "variacion" | "senal" | "sentimiento";
type Orden = "noticias" | "correlacion" | "variacion";
const GRUPOS: Grupo[] = ["propiedad", "proveedores", "clientes", "competencia"];
const TITULO: Record<Grupo, string> = { proveedores: "Proveedores", clientes: "Clientes", competencia: "Competencia", propiedad: "Propiedad" };
const HUB: Record<Grupo, string> = { proveedores: "proveedores", clientes: "clientes", competencia: "en competencia", propiedad: "en propiedad" };
const FUENTE: Record<Relacion["fuente"], string> = { cmf: "CMF", gleif: "GLEIF", noticias: "Noticias (cálculo propio)", llm: "Titulares, leídos por el LLM" };
const ROL: Record<Rol, string> = { proveedor: "Proveedor", cliente: "Cliente", competidor: "Competidor", controlador: "Controlador", filial: "Filial", grupo: "Mismo grupo", conjunta: "Aparecen juntas" };
/** Rol principal de cada grupo: el que se describe en la tarjeta. */
const PRINCIPAL: Record<Grupo, Rol[]> = { proveedores: ["proveedor"], clientes: ["cliente"], competencia: ["competidor"], propiedad: ["controlador", "filial", "grupo"] };
const dia = (iso: string) => `${fechaCorta(iso)}-${iso.slice(0, 4)}`;
const signo = (v: number) => (v > 0 ? "▲" : v < 0 ? "▼" : "●");
const esDemo = (r: Relacion) => r.respaldo.includes("Demostración");

function metrica(e: Empresa, c: Color): number | null {
  if (c === "variacion") return e.variacion ?? null;
  if (c === "senal") return e.senal ?? null;
  return e.sentimiento ?? null;
}
/** Fondo de la tarjeta: verde o rojo con intensidad según el valor; gris si es casi cero; sin color sin dato. */
function fondo(e: Empresa, c: Color): React.CSSProperties {
  const v = metrica(e, c);
  if (v === null) return {};
  if (Math.abs(v) < 0.05) return { background: "var(--neus)" };
  const escala = c === "variacion" ? Math.min(Math.abs(v) / 3, 1) : Math.min(Math.abs(v), 1);
  const color = v > 0 ? "var(--pos)" : "var(--neg)";
  return { background: `color-mix(in srgb, ${color} ${Math.round(10 + escala * 26)}%, var(--sf))`, borderColor: `color-mix(in srgb, ${color} 55%, var(--bd))` };
}

const principal = (v: Vinculo) => v.relaciones.filter((r) => PRINCIPAL[v.grupo].includes(r.rol)).sort((a, b) => (b.noticias ?? 0) - (a.noticias ?? 0))[0];
const evidencia = (v: Vinculo) => v.relaciones.filter((r) => r.rol !== "conjunta").reduce((s, r) => s + (r.noticias ?? 0), 0);
const conjunta = (v: Vinculo) => v.relaciones.find((r) => r.rol === "conjunta");

function frase(r: Relacion, centro: Empresa): string {
  const c = centro.simbolo;
  switch (r.rol) {
    case "proveedor": return `Proveedor de ${c}`;
    case "cliente": return `Cliente de ${c}`;
    case "competidor": return `Compite con ${c}`;
    case "controlador": return `Controlador de ${c}`;
    case "filial": return `Controlada por ${c}`;
    case "grupo": return `Mismo grupo económico que ${c}`;
    default: return `Aparecen juntas en ${r.noticias} noticias`;
  }
}

function BarraTono({ t }: { t: Tono }) {
  const total = t.positiva + t.negativa + t.neutra + t.no_relevante;
  if (!total) return null;
  const w = (n: number) => `${(100 * n) / total}%`;
  return (
    <span className="tono" title={`${t.positiva} positivas, ${t.negativa} negativas, ${t.neutra} neutras, ${t.no_relevante} no relevantes`}>
      <i className="pos" style={{ width: w(t.positiva) }} /><i className="neu" style={{ width: w(t.neutra) }} />
      <i className="neg" style={{ width: w(t.negativa) }} /><i className="nr" style={{ width: w(t.no_relevante) }} />
    </span>
  );
}

function Estado({ r }: { r: Relacion }) {
  if (r.estado === "propuesta") return <span className="estado-rel propuesta" title="Propuesta por el LLM desde los titulares; en el sistema la aprueba el Administrador (CU_32)">propuesta</span>;
  if (esDemo(r)) return <span className="demo" title={r.respaldo}>demo</span>;
  return null;
}

/** Tarjeta compacta (dos líneas, alto fijo): así cada columna sabe cuántas caben en la pantalla. */
function Tarjeta({ v, color, alElegir, alCentrar, refDe }: {
  v: Vinculo; color: Color; alElegir: () => void; alCentrar: () => void; refDe: (el: HTMLElement | null) => void;
}) {
  const e = v.empresa, p = principal(v), c = conjunta(v);
  const otros = [...new Set(v.relaciones.filter((r) => r !== p && r.rol !== "conjunta").map((r) => ROL[r.rol].toLowerCase()))];
  const n = evidencia(v);
  const detalle = p ? p.respaldo.replace(/ Demostración:.*$/, "") : "Mismo sector del catálogo";
  const ayuda = [e.nombre, detalle, p?.estado === "propuesta" ? "Propuesta por el LLM desde los titulares (sin revisar)" : "", otros.length ? `También: ${otros.join(", ")}` : "",
    n ? `${n} ${n === 1 ? "titular" : "titulares"} de respaldo` : "", c ? `Aparecen juntas en ${c.noticias} noticias` : "",
    e.simbolo ? `Correlación ${e.correlacion === null ? "s/d" : num(e.correlacion, 2, true)} · señal ${e.senal == null ? "s/d" : num(e.senal, 2, true)}` : "Fuera del catálogo del MSCI IPSA",
    e.simbolo ? "Doble clic para centrar el mapa" : ""].filter(Boolean).join("\n");
  return (
    <button ref={refDe} className={`tarjeta ${e.simbolo ? "" : "externa"} ${!p ? "par-sector" : ""}`} style={fondo(e, color)} onClick={alElegir} onDoubleClick={alCentrar} title={ayuda}>
      <span className="t-cab">
        <b className="t-nom">{e.simbolo ?? e.nombre}</b>
        <span className="t-der">
          {e.variacion !== undefined && <span className={`num ${e.variacion > 0 ? "up" : e.variacion < 0 ? "dn" : ""}`}>{signo(e.variacion)} {pct(e.variacion)}</span>}
        </span>
      </span>
      <span className="t-lin t-det">
        <span className="t-txt">{detalle}{otros.length > 0 && <span className="t-otros"> · {otros.join(", ")}</span>}</span>
        {p && esDemo(p) && <span className="demo">demo</span>}
        {n > 0 && <span className="t-n">{n} tit.</span>}
      </span>
    </button>
  );
}

/** Tarjeta "+N más": abre la lista completa del grupo. */
function Mas({ n, alAbrir, refDe }: { n: number; alAbrir: () => void; refDe: (el: HTMLElement | null) => void }) {
  return (
    <button ref={refDe} className="tarjeta mas" onClick={alAbrir} title="Ver la lista completa">
      <span className="t-cab"><b>+{n} más</b></span>
      <span className="t-lin sub">ver la lista completa</span>
    </button>
  );
}

interface Linea { d: string; grupo: Grupo }
interface Hub { x: number; y: number; grupo: Grupo; n: number }

interface Props { sel: string | null; seguidos: Resumen[]; setSel: (s: string) => void; verEnInicio: (s: string) => void; abrirNoticia: (id: number) => void }

export function PaginaRelaciones({ sel, seguidos, setSel, verEnInicio, abrirNoticia }: Props) {
  const simbolo = sel ?? "FALABELLA";
  const [m, setM] = useState<Mapa | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [color, setColor] = useState<Color>("variacion");
  const [orden, setOrden] = useState<Orden>("noticias");
  const [elegido, setElegido] = useState<Vinculo | null>(null);
  const [lista, setLista] = useState<Grupo | null>(null);   // grupo cuya lista completa se muestra
  const [ayuda, setAyuda] = useState(false);
  const [cap, setCap] = useState<Record<Grupo, number>>({ proveedores: 99, clientes: 99, competencia: 99, propiedad: 99 });

  useEffect(() => {
    let vigente = true; // si se cambia de activo antes de que llegue la respuesta, se descarta la anterior
    setError(null); setElegido(null);
    api.relaciones(simbolo).then((r) => { if (vigente) setM(r); })
      .catch((e) => { if (vigente) setError(e instanceof ErrorPlan ? `${e.message} Disponible en el plan ${e.planRequerido}.` : "No se pudo cargar el mapa."); });
    return () => { vigente = false; };
  }, [simbolo]);

  const grupos = useMemo(() => {
    const out: Record<Grupo, Vinculo[]> = { proveedores: [], clientes: [], competencia: [], propiedad: [] };
    if (!m) return out;
    const clave = (v: Vinculo) => orden === "noticias" ? evidencia(v) * 10 + (principal(v) ? 1 : 0)
      : orden === "correlacion" ? (v.empresa.correlacion ?? -2) : (v.empresa.variacion ?? -99);
    for (const v of m.vinculos) out[v.grupo].push(v);
    for (const g of GRUPOS) out[g].sort((a, b) => clave(b) - clave(a));
    return out;
  }, [m, orden]);

  // ---------- líneas: de cada tarjeta al nodo de su grupo y de ahí al activo central (se miden en pantalla)
  const lienzo = useRef<HTMLDivElement>(null);
  const contenedores = useRef<Partial<Record<Grupo, HTMLDivElement | null>>>({});
  // cuántas tarjetas caben en cada columna (alto fijo de tarjeta) o fila (ancho fijo); el resto queda en "+N más"
  const medirCapacidad = useCallback(() => {
    const ALTO = 50, ANCHO = 210, GAP = 6;
    const nuevo = { proveedores: 99, clientes: 99, competencia: 99, propiedad: 99 } as Record<Grupo, number>;
    for (const g of GRUPOS) {
      const el = contenedores.current[g];
      if (!el) continue;
      nuevo[g] = Math.max(1, g === "competencia" || g === "propiedad"
        ? Math.floor((el.clientWidth + GAP) / (ANCHO + GAP)) : Math.floor((el.clientHeight + GAP) / (ALTO + GAP)));
    }
    setCap((c) => (GRUPOS.every((g) => c[g] === nuevo[g]) ? c : nuevo));
  }, []);
  useLayoutEffect(() => {
    medirCapacidad();
    const ro = new ResizeObserver(() => medirCapacidad());
    for (const el of Object.values(contenedores.current)) if (el) ro.observe(el);
    return () => ro.disconnect();
  }, [medirCapacidad, m]);
  const visibles = (g: Grupo) => (grupos[g].length > cap[g] ? grupos[g].slice(0, cap[g] - 1) : grupos[g]);
  const centroRef = useRef<HTMLDivElement>(null);
  const tarjetas = useRef(new Map<string, { el: HTMLElement; grupo: Grupo }>());
  const [geo, setGeo] = useState<{ w: number; h: number; lineas: Linea[]; hubs: Hub[]; centro: Linea[] }>({ w: 0, h: 0, lineas: [], hubs: [], centro: [] });
  const refDe = (k: string, grupo: Grupo) => (el: HTMLElement | null) => { if (el) tarjetas.current.set(k, { el, grupo }); else tarjetas.current.delete(k); };
  const medir = useCallback(() => {
    const base = lienzo.current?.getBoundingClientRect(), c = centroRef.current?.getBoundingClientRect();
    if (!base || !c) return;
    const rel = (r: DOMRect) => ({ l: r.left - base.left, r: r.right - base.left, t: r.top - base.top, b: r.bottom - base.top, cx: r.left + r.width / 2 - base.left, cy: r.top + r.height / 2 - base.top });
    const C = rel(c);
    const hubs: Record<Grupo, Hub> = {
      proveedores: { x: C.l - 64, y: C.cy, grupo: "proveedores", n: 0 },
      clientes: { x: C.r + 64, y: C.cy, grupo: "clientes", n: 0 },
      competencia: { x: C.cx, y: C.b + 30, grupo: "competencia", n: 0 },
      propiedad: { x: C.cx, y: C.t - 30, grupo: "propiedad", n: 0 },
    };
    // los nodos de arriba y abajo quedan a medio camino entre el activo central y su fila de tarjetas
    const fila = (g: Grupo) => contenedores.current[g]?.getBoundingClientRect();
    const abajo = fila("competencia"), arriba = fila("propiedad");
    if (abajo) hubs.competencia.y = (C.b + abajo.top - base.top) / 2;
    if (arriba) hubs.propiedad.y = (C.t + arriba.bottom - base.top) / 2;
    const lineas: Linea[] = [];
    for (const { el, grupo } of tarjetas.current.values()) {
      const T = rel(el.getBoundingClientRect()), h = hubs[grupo];
      h.n++;
      if (grupo === "proveedores") lineas.push({ grupo, d: `M${T.r},${T.cy} C${(T.r + h.x) / 2},${T.cy} ${(T.r + h.x) / 2},${h.y} ${h.x},${h.y}` });
      else if (grupo === "clientes") lineas.push({ grupo, d: `M${T.l},${T.cy} C${(T.l + h.x) / 2},${T.cy} ${(T.l + h.x) / 2},${h.y} ${h.x},${h.y}` });
      else if (grupo === "competencia") lineas.push({ grupo, d: `M${T.cx},${T.t} C${T.cx},${(T.t + h.y) / 2} ${h.x},${(T.t + h.y) / 2} ${h.x},${h.y}` });
      else lineas.push({ grupo, d: `M${T.cx},${T.b} C${T.cx},${(T.b + h.y) / 2} ${h.x},${(T.b + h.y) / 2} ${h.x},${h.y}` });
    }
    const activos = Object.values(hubs).filter((h) => h.n > 0);
    const hasta = (h: Hub) => h.grupo === "proveedores" ? `${C.l},${C.cy}` : h.grupo === "clientes" ? `${C.r},${C.cy}` : h.grupo === "competencia" ? `${C.cx},${C.b}` : `${C.cx},${C.t}`;
    setGeo({ w: base.width, h: base.height, lineas, hubs: activos, centro: activos.map((h) => ({ grupo: h.grupo, d: `M${h.x},${h.y} L${hasta(h)}` })) });
  }, []);
  useLayoutEffect(() => {
    // se vuelve a medir si cambia el tamaño del lienzo o de cualquier tarjeta, al cargar las fuentes y al acomodarse la página
    medir();
    const ro = new ResizeObserver(() => medir());
    if (lienzo.current) ro.observe(lienzo.current);
    if (centroRef.current) ro.observe(centroRef.current);
    for (const { el } of tarjetas.current.values()) ro.observe(el);
    const cuadro = requestAnimationFrame(() => medir());
    document.fonts?.ready.then(() => medir());
    window.addEventListener("resize", medir);
    return () => { ro.disconnect(); cancelAnimationFrame(cuadro); window.removeEventListener("resize", medir); };
  }, [medir, grupos, color, m, cap]);

  const c = m?.centro;
  const VACIO: Record<Grupo, string> = {
    proveedores: "No se detectaron proveedores en los titulares.",
    clientes: "No se detectaron clientes empresa en los titulares.",
    competencia: "Sin competidores detectados y único emisor de su sector.",
    propiedad: "Sin relaciones de propiedad registradas.",
  };
  const columna = (g: Grupo) => (
    <div className={`col col-${g}`}>
      <div className="col-tit">{TITULO[g]} <span className="sub">{grupos[g].length}</span></div>
      <div className={g === "competencia" || g === "propiedad" ? "fila-tarjetas" : "pila-tarjetas"} ref={(el) => { contenedores.current[g] = el; }}>
        {visibles(g).map((v) => (
          <Tarjeta key={v.empresa.id} v={v} color={color} refDe={refDe(String(v.empresa.id), g)}
            alElegir={() => setElegido(v)} alCentrar={() => v.empresa.simbolo && setSel(v.empresa.simbolo)} />
        ))}
        {grupos[g].length > cap[g] && <Mas n={grupos[g].length - visibles(g).length} alAbrir={() => setLista(g)} refDe={refDe(`mas-${g}`, g)} />}
        {grupos[g].length === 0 && <p className="sub col-vacia">{VACIO[g]}</p>}
      </div>
    </div>
  );

  return (
    <main className="pagina ajustada">
      <div className="pag-cab">
        <div className="pag-titulo"><h1>Mapa de relaciones</h1><span className="sub">· cadena de valor de {simbolo}</span></div>
        <div className="controles-mapa">
          <span className="sub">Colorear por</span>
          <div className="chips">
            {([["variacion", "Variación del día"], ["senal", "Señal"], ["sentimiento", "Sentimiento"]] as [Color, string][]).map(([k, t]) =>
              <button key={k} className={`chip ${color === k ? "on" : ""}`} onClick={() => setColor(k)}>{t}</button>)}
          </div>
          <span className="sub">Ordenar por</span>
          <div className="chips">
            {([["noticias", "Titulares"], ["correlacion", "Correlación"], ["variacion", "Variación"]] as [Orden, string][]).map(([k, t]) =>
              <button key={k} className={`chip ${orden === k ? "on" : ""}`} onClick={() => setOrden(k)}>{t}</button>)}
          </div>
        </div>
      </div>
      <div className="chips pag-filtros">
        {seguidos.map((a) => <button key={a.simbolo} className={`chip ${a.simbolo === simbolo ? "on" : ""}`} onClick={() => setSel(a.simbolo)}>{a.simbolo}</button>)}
        <span className="sub ayuda-busca">o busca cualquier emisor arriba · clic en una empresa para ver el detalle, doble clic para centrar el mapa en ella</span>
      </div>
      {error && <div className="card vacio">{error}</div>}
      {m && c && !error && (
        <section className="card splc">
          <div className="splc-ayuda">
            <button className="btn chico" onClick={() => setAyuda(!ayuda)} aria-expanded={ayuda}>ⓘ Cómo leer el mapa</button>
            {ayuda && (
              <div className="info-panel splc-nota" role="note">
                <p>
            <b>Proveedores, clientes y competencia:</b> relaciones leídas en titulares reales por un LLM (demostración de RF-31); quedan como
            <span className="estado-rel propuesta">propuesta</span> hasta que el Administrador las apruebe (CU_32). Cada una muestra cuántos titulares la respaldan.
            {" "}Las empresas con borde punteado están fuera del catálogo del MSCI IPSA.
            {" "}<b>Propiedad:</b> las marcadas <span className="demo">demo</span> se cargaron a mano; en el sistema provienen de la CMF y de GLEIF.
            {" "}<b>Correlación:</b> de los retornos diarios en las últimas {m.parametros.jornadas_correlacion} jornadas comunes; describe, no anticipa.
            {" "}El color indica la métrica elegida: verde al alza, rojo a la baja, gris cerca de cero.
            {m.parametros.solo_conjunta > 0 && ` No se muestran ${m.parametros.solo_conjunta} emisores que solo aparecen junto a ${c.simbolo} en titulares, sin una relación de negocio detectada.`}
            {" "}Pasa el cursor por una tarjeta para ver su correlación y señal; haz clic para ver el respaldo.
                </p>
              </div>
            )}
          </div>
          <div className="splc-lienzo" ref={lienzo}>
            <svg className="splc-lineas" width={geo.w} height={geo.h} aria-hidden="true">
              {[...geo.lineas, ...geo.centro].map((l, k) => <path key={k} d={l.d} className={`l-${l.grupo}`} />)}
              {geo.hubs.map((h) => {
                const lado = h.grupo === "competencia" || h.grupo === "propiedad";
                return (
                  <g key={h.grupo}>
                    <rect x={h.x - 6} y={h.y - 6} width={12} height={12} rx={2} className={`hub l-${h.grupo}`} />
                    <text x={lado ? h.x + 14 : h.x} y={lado ? h.y + 4 : h.y - 14} className={`hub-txt ${lado ? "izq" : ""}`}>{grupos[h.grupo].length} {HUB[h.grupo]}</text>
                  </g>
                );
              })}
            </svg>
            {grupos.propiedad.length > 0 && columna("propiedad")}
            {columna("proveedores")}
            <div className="col-centro">
              <div className="centro-tarjeta" ref={centroRef} style={{ ...fondo(c, color), borderColor: undefined }}>
                <div className="fila-entre"><b className="c-sim">{c.simbolo}</b>{c.variacion !== undefined && <span className={`num ${c.variacion > 0 ? "up" : c.variacion < 0 ? "dn" : ""}`}>{signo(c.variacion)} {pct(c.variacion)}</span>}</div>
                <div className="c-nom">{c.nombre}</div>
                <div className="sub">{c.sector} · cierre {c.cierre !== undefined && num(c.cierre, c.cierre >= 1000 ? 0 : 2)}{c.fecha && ` (${fechaCorta(c.fecha)})`}</div>
                <dl className="c-datos">
                  <div><dt>Señal</dt><dd className="num">{c.senal == null ? "s/d" : num(c.senal, 2, true)}</dd></div>
                  <div><dt>Sentimiento</dt><dd className="num">{c.sentimiento == null ? "s/d" : num(c.sentimiento, 2, true)}</dd></div>
                  <div><dt>Noticias (3 jorn.)</dt><dd className="num">{c.n_eventos ?? 0}</dd></div>
                </dl>
              </div>
            </div>
            {columna("clientes")}
            {columna("competencia")}
          </div>
        </section>
      )}
      {lista && m && (
        <ListaGrupo titulo={`${TITULO[lista]} de ${m.centro.simbolo}`} items={grupos[lista]} alCerrar={() => setLista(null)}
          alElegir={(v) => { setLista(null); setElegido(v); }} />
      )}
      {elegido && m && <DetalleEmpresa v={elegido} centro={m.centro} alCerrar={() => setElegido(null)} alCentrar={(s) => setSel(s)} verEnInicio={verEnInicio} abrirNoticia={abrirNoticia} />}
    </main>
  );
}

function ListaGrupo({ titulo, items, alCerrar, alElegir }: { titulo: string; items: Vinculo[]; alCerrar: () => void; alElegir: (v: Vinculo) => void }) {
  useEffect(() => {
    const tecla = (ev: KeyboardEvent) => { if (ev.key === "Escape") alCerrar(); };
    document.addEventListener("keydown", tecla);
    return () => document.removeEventListener("keydown", tecla);
  }, [alCerrar]);
  return (
    <div className="velo" onMouseDown={alCerrar}>
      <aside className="cajon" role="dialog" aria-label={titulo} onMouseDown={(ev) => ev.stopPropagation()}>
        <div className="fila-entre"><h2 className="h">{titulo} <span className="sub">{items.length}</span></h2><button className="ico" onClick={alCerrar} aria-label="Cerrar">✕</button></div>
        <div className="pila-tarjetas lista-grupo">
          {items.map((v) => <Tarjeta key={v.empresa.id} v={v} color="variacion" refDe={() => undefined} alElegir={() => alElegir(v)} alCentrar={() => undefined} />)}
        </div>
      </aside>
    </div>
  );
}

function DetalleEmpresa({ v, centro, alCerrar, alCentrar, verEnInicio, abrirNoticia }: {
  v: Vinculo; centro: Empresa; alCerrar: () => void; alCentrar: (s: string) => void; verEnInicio: (s: string) => void; abrirNoticia: (id: number) => void;
}) {
  const e = v.empresa;
  useEffect(() => {
    const tecla = (ev: KeyboardEvent) => { if (ev.key === "Escape") alCerrar(); };
    document.addEventListener("keydown", tecla);
    return () => document.removeEventListener("keydown", tecla);
  }, [alCerrar]);
  const rels = [...v.relaciones].sort((a, b) => (a.rol === "conjunta" ? 1 : 0) - (b.rol === "conjunta" ? 1 : 0) || (b.noticias ?? 0) - (a.noticias ?? 0));
  return (
    <div className="velo" onMouseDown={alCerrar}>
      <aside className="cajon" role="dialog" aria-label={`Relación con ${e.nombre}`} onMouseDown={(ev) => ev.stopPropagation()}>
        <div className="fila-entre"><span className="sub">Relación de {centro.simbolo} con</span><button className="ico" onClick={alCerrar} aria-label="Cerrar">✕</button></div>
        <h2 className="cajon-titulo">{e.nombre}</h2>
        <div className="meta">{e.simbolo ? <><span className="emp">{e.simbolo}</span><span>{e.sector}</span></> : <span>Empresa fuera del catálogo del MSCI IPSA</span>}</div>
        {e.simbolo && (
          <>
            <dl className="c-datos cajon-datos">
              <div><dt>Variación del día</dt><dd className={`num ${(e.variacion ?? 0) > 0 ? "up" : (e.variacion ?? 0) < 0 ? "dn" : ""}`}>{e.variacion === undefined ? "s/d" : `${signo(e.variacion)} ${pct(e.variacion)}`}</dd></div>
              <div><dt>Señal</dt><dd className="num">{e.senal == null ? "s/d" : num(e.senal, 2, true)}</dd></div>
              <div><dt>Correlación con {centro.simbolo}</dt><dd className="num">{e.correlacion === null ? "s/d" : num(e.correlacion, 2, true)}</dd></div>
            </dl>
            <div className="cajon-acciones">
              <button className="btn pr" onClick={() => { alCerrar(); alCentrar(e.simbolo!); }}>Centrar el mapa aquí</button>
              <button className="btn" onClick={() => verEnInicio(e.simbolo!)}>Ver en el gráfico</button>
            </div>
          </>
        )}
        {v.mismo_sector && <p className="sub">Ambas pertenecen al sector {e.sector} del catálogo.</p>}
        {rels.map((r) => (
          <div key={r.id} className={`rel ${r.rol === "conjunta" ? "g-conjunta" : "g-propiedad"}`}>
            <div className="fila-entre"><b>{frase(r, centro)}</b><Estado r={r} /></div>
            <div className="meta"><span>Fuente: {FUENTE[r.fuente]}</span><span>· actualizada el {dia(r.actualizada_en)}</span></div>
            <p className="rel-respaldo">{r.respaldo.replace(/ Demostración:.*$/, "")}</p>
            {r.tono && (
              <div className="tono-fila">
                <BarraTono t={r.tono} />
                <span className="sub">{r.tono.positiva} positivas · {r.tono.negativa} negativas · {r.tono.neutra} neutras · {r.tono.no_relevante} no relevantes</span>
              </div>
            )}
            {r.titulares && r.titulares.length > 0 && (
              <div className="lista-breve">
                {r.titulares.map((t) => (
                  <button key={t.id} className="breve" onClick={() => abrirNoticia(t.id)}>
                    <span className="t">{t.titulo}</span><span className="meta"><span>{t.fuente}</span><span>· {dia(t.publicada_en)}</span></span>
                  </button>
                ))}
                {(r.noticias ?? 0) > r.titulares.length && <span className="sub">y {(r.noticias ?? 0) - r.titulares.length} más.</span>}
              </div>
            )}
          </div>
        ))}
      </aside>
    </div>
  );
}
