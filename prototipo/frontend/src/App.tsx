// Pantalla principal (CU_13) con la disposición por defecto y su personalización con widgets (CU_17, plan Pro),
// y las páginas de noticias (CU_10, CU_09) y mapa de relaciones (CU_14).
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Responsive, WidthProvider, type Layout } from "react-grid-layout";
import "react-grid-layout/css/styles.css";
import "react-resizable/css/styles.css";
import { api, ErrorPlan, type ActivoBreve, type Casilla, type Cuenta, type Ficha, type Notificacion, type Referencia, type Resumen, type Senal, type Serie, type Widget } from "./api";
import { DetalleNoticia } from "./componentes/DetalleNoticia";
import { PaginaNoticias } from "./paginas/Noticias";
import { PaginaRelaciones } from "./paginas/Relaciones";
import { ModuloGrafico, ModuloNoticias, ModuloReferencias, WidgetAlertas, WidgetComparacion, WidgetCotizacion, WidgetMacro, WidgetMapaCalor, WidgetSeguimiento } from "./modulos";

const Grilla = WidthProvider(Responsive);
const NOMBRE = "[Nombre]";
/** Tamaño inicial de cada widget al agregarlo (columnas de 12, filas de 24 px). */
const TAMANO: Record<string, [number, number]> = {
  grafico: [6, 19], noticias: [3, 19], referencias: [3, 19], cotizacion: [3, 7], seguimiento: [4, 11],
  comparacion: [5, 11], mapa_calor: [7, 11], macro: [3, 10], alertas: [4, 12],
};

/** Tamaño mínimo de cada recuadro: bajo esto el contenido deja de leerse (el servidor valida lo mismo). */
const MINIMO: Record<string, [number, number]> = {
  grafico: [4, 11], noticias: [2, 8], referencias: [2, 8], cotizacion: [2, 7], seguimiento: [3, 7],
  comparacion: [3, 7], mapa_calor: [3, 7], macro: [2, 7], alertas: [2, 7],
};
const conMinimos = (p: Casilla[]) => p.map((c) => {
  const [minW, minH] = MINIMO[c.i] ?? [2, 6];
  return { ...c, w: Math.max(c.w, minW), h: Math.max(c.h, minH), minW, minH };
});

/** Alto de la grilla en filas: la disposición por defecto la ocupa completa y la página no se desplaza. */
const FILAS = 19;
const MARGEN = 16;
const ALTO_BARRA = 60;
const RELLENO = 18;

/** ¿Cabe un recuadro de w × h en (x, y) sin chocar con los demás? */
function libre(p: Casilla[], x: number, y: number, w: number, h: number): boolean {
  if (x < 0 || y < 0 || x + w > 12 || y + h > FILAS) return false;
  return p.every((c) => x + w <= c.x || c.x + c.w <= x || y + h <= c.y || c.y + c.h <= y);
}

/** Ubica un widget nuevo: primero en un hueco libre; si no hay, achica el recuadro al que más le sobra alto. */
function ubicar(p: Casilla[], codigo: string, tam: [number, number], min: [number, number]): Casilla[] | null {
  for (const [w, h] of [tam, [tam[0], min[1]], min] as [number, number][]) {
    for (let y = 0; y + h <= FILAS; y++) for (let x = 0; x + w <= 12; x++) {
      if (libre(p, x, y, w, h)) return [...p, { i: codigo, x, y, w, h }];
    }
  }
  const holgura = (c: Casilla) => c.h - (MINIMO[c.i]?.[1] ?? 6);
  const candidatos = [...p].filter((c) => c.w >= min[0] && holgura(c) >= min[1]).sort((a, b) => holgura(b) - holgura(a));
  const c = candidatos[0];
  if (!c) return null;
  const h = Math.min(tam[1], holgura(c));
  return [...p.map((d) => (d.i === c.i ? { ...d, h: d.h - h } : d)), { i: codigo, x: c.x, y: c.y + c.h - h, w: c.w, h }];
}

/** Representación estable de una disposición, para comparar si cambió. */
const clave = (p: Casilla[]) => JSON.stringify([...p].sort((a, b) => a.i.localeCompare(b.i)).map(({ i, x, y, w, h }) => [i, x, y, w, h]));

function leer(k: string): string | null { try { return localStorage.getItem(k); } catch { return null; } }
function guardar(k: string, v: string) { try { localStorage.setItem(k, v); } catch { /* sin almacenamiento */ } }

/** Aplica el tema en <html> antes de renderizar, para que el gráfico lea los colores correctos. */
function aplicarTema(t: string): string {
  document.documentElement.dataset.theme = t;
  guardar("tema", t);
  return t;
}
function temaInicial(): string {
  const t = leer("tema");
  if (t === "light" || t === "dark") return aplicarTema(t);
  return aplicarTema(window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light");
}

/** Cierra un panel desplegable al hacer clic fuera de él o con Escape. */
function useCerrarFuera(abierto: boolean, ref: React.RefObject<HTMLElement>, cerrar: () => void) {
  useEffect(() => {
    if (!abierto) return;
    const fuera = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) cerrar(); };
    const tecla = (e: KeyboardEvent) => { if (e.key === "Escape") cerrar(); };
    document.addEventListener("mousedown", fuera); document.addEventListener("keydown", tecla);
    return () => { document.removeEventListener("mousedown", fuera); document.removeEventListener("keydown", tecla); };
  }, [abierto, ref, cerrar]);
}

type Vista = "inicio" | "noticias" | "relaciones";
/** Rutas: #/noticias, #/noticias/<id> (abre el detalle), #/relaciones y #/relaciones/<símbolo>. */
const ruta = () => {
  const [v, arg] = window.location.hash.replace(/^#\/?/, "").split("/");
  const vista: Vista = v === "noticias" || v === "relaciones" ? v : "inicio";
  return { vista, noticia: vista === "noticias" && /^\d+$/.test(arg ?? "") ? Number(arg) : null,
           simbolo: vista === "relaciones" && arg ? decodeURIComponent(arg).toUpperCase() : null };
};
const vistaDeRuta = (): Vista => ruta().vista;

function Logo() {
  return (
    <svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true">
      <rect width="30" height="30" rx="8" fill="var(--pr)" />
      <path d="M6 19 L11 14 L15 17 L20 10 L24 12" fill="none" stroke="var(--sf)" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="24" cy="12" r="3" fill="var(--sn)" stroke="var(--sf)" strokeWidth="1.5" />
    </svg>
  );
}

function Buscador({ alElegir }: { alElegir: (s: string) => void }) {
  const [q, setQ] = useState("");
  const [res, setRes] = useState<ActivoBreve[]>([]);
  const [abierto, setAbierto] = useState(false);
  useEffect(() => {
    if (!q.trim()) { setRes([]); return; }
    const t = setTimeout(() => api.buscar(q).then(setRes).catch(() => setRes([])), 150);
    return () => clearTimeout(t);
  }, [q]);
  const elegir = (s: string) => { alElegir(s); setQ(""); setAbierto(false); };
  return (
    <div className="buscador">
      <input value={q} placeholder="Buscar activo por nombre o símbolo…" aria-label="Buscar activo"
        onChange={(e) => { setQ(e.target.value); setAbierto(true); }}
        onKeyDown={(e) => { if (e.key === "Enter" && res[0]) elegir(res[0].simbolo); if (e.key === "Escape") setAbierto(false); }}
        onBlur={() => setTimeout(() => setAbierto(false), 150)} />
      {abierto && res.length > 0 && (
        <ul className="buscador-lista" role="listbox">
          {res.map((a) => (
            <li key={a.simbolo} role="option" onMouseDown={() => elegir(a.simbolo)}>
              <b>{a.simbolo}</b> <span className="sub">{a.nombre}</span><span className="buscador-sector">{a.seguido ? "★ " : ""}{a.sector}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function App() {
  const [vista, setVista] = useState<Vista>(vistaDeRuta);
  const [noticiaAbierta, setNoticiaAbierta] = useState<number | null>(null);
  const [activoNoticias, setActivoNoticias] = useState<string | null>(null);
  useEffect(() => {
    const f = () => {
      const r = ruta();
      setVista(r.vista);
      if (r.noticia !== null) setNoticiaAbierta(r.noticia);
      if (r.simbolo) setSel(r.simbolo);
    };
    f();
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);
  const ir = (v: Vista) => { window.location.hash = v === "inicio" ? "" : `/${v}`; setVista(v); };
  const verEnInicio = (s: string) => { setSel(s); setNoticiaAbierta(null); ir("inicio"); };
  const alBuscar = (s: string) => { if (vista === "noticias") setActivoNoticias(s); else setSel(s); };
  const cerrarNoticia = useCallback(() => setNoticiaAbierta(null), []);
  const [tema, setTema] = useState(temaInicial);
  const [cuenta, setCuenta] = useState<Cuenta | null>(null);
  const [seguidos, setSeguidos] = useState<Resumen[]>([]);
  const [sel, setSel] = useState<string | null>(leer("activo"));
  const [periodo, setPeriodo] = useState<string>("1M");
  const [ficha, setFicha] = useState<Ficha | null>(null);
  const [serie, setSerie] = useState<Serie | null>(null);
  const [senal, setSenal] = useState<Senal | null>(null);
  const [refs, setRefs] = useState<Referencia[]>([]);
  const [mercado, setMercado] = useState<Resumen[]>([]);
  const [macro, setMacro] = useState<Referencia[]>([]);
  const [notifs, setNotifs] = useState<Notificacion[]>([]);
  const [catalogo, setCatalogo] = useState<Widget[]>([]);
  const [pantalla, setPantalla] = useState<Casilla[]>([]);
  const [personalizada, setPersonalizada] = useState(false);
  const [ancho, setAncho] = useState("lg");
  const [info, setInfo] = useState(false);
  const [menu, setMenu] = useState(false);
  const infoRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const ultimaGuardada = useRef(""); // para no guardar si al soltar nada cambió
  const anterior = useRef<Casilla[]>([]); // para deshacer un movimiento que no cabe
  const [version, setVersion] = useState(0); // al cambiarla, la grilla vuelve a leer la disposición
  const [desborde, setDesborde] = useState<string | null>(null); // aviso durante un arrastre o cambio de tamaño
  const [altoVentana, setAltoVentana] = useState(window.innerHeight);
  useEffect(() => {
    const f = () => setAltoVentana(window.innerHeight);
    window.addEventListener("resize", f);
    return () => window.removeEventListener("resize", f);
  }, []);
  const altoFila = Math.max(14, Math.floor((altoVentana - ALTO_BARRA - 2 * RELLENO - (FILAS - 1) * MARGEN) / FILAS));
  useCerrarFuera(info, infoRef, () => setInfo(false));
  useCerrarFuera(menu, menuRef, () => setMenu(false));
  const [aviso, setAviso] = useState<string | null>(null);
  const avisoT = useRef<number>();

  const avisar = (m: string, ms = 4500) => { setAviso(m); window.clearTimeout(avisoT.current); avisoT.current = window.setTimeout(() => setAviso(null), ms); };
  const cargarSeguidos = useCallback(() => api.seguimiento().then((s) => { setSeguidos(s); return s; }), []);

  useEffect(() => {
    api.cuenta().then((c) => {
      setCuenta(c);
      if (c.personalizar_pantalla) api.widgets().then(setCatalogo);
      if (c.alertas) api.notificaciones().then(setNotifs);
    });
    api.referencias().then(setRefs);
    api.pantalla().then((p) => { setPantalla(p.distribucion); setPersonalizada(p.personalizada); ultimaGuardada.current = clave(p.distribucion); anterior.current = p.distribucion; });
    cargarSeguidos().then((s) => setSel((act) => act ?? s[0]?.simbolo ?? "SQM-B"));
  }, [cargarSeguidos]);

  const presentes = useMemo(() => new Set(pantalla.map((c) => c.i)), [pantalla]);
  useEffect(() => { if ((presentes.has("mapa_calor") || presentes.has("referencias")) && !mercado.length) api.mercado().then(setMercado); }, [presentes, mercado.length]);
  useEffect(() => { if (presentes.has("macro") && !macro.length) api.macro().then(setMacro); }, [presentes, macro.length]);

  useEffect(() => {
    if (!sel) return;
    guardar("activo", sel);
    api.ficha(sel).then(setFicha);
    api.senal(sel).then(setSenal).catch(() => setSenal(null));
  }, [sel, seguidos]);

  useEffect(() => {
    if (!sel) return;
    api.precios(sel, periodo).then(setSerie).catch((e) => {
      if (e instanceof ErrorPlan) { avisar(`${e.message} Disponible en el plan ${e.planRequerido}.`); setPeriodo("1A"); }
    });
  }, [sel, periodo]);

  const alternarSeguir = async () => {
    if (!ficha) return;
    try {
      if (ficha.seguido) await api.dejarDeSeguir(ficha.simbolo); else await api.seguir(ficha.simbolo);
      await cargarSeguidos();
    } catch (e) {
      if (e instanceof ErrorPlan) avisar(`${e.message} Cambia al plan ${e.planRequerido} para seguir más.`);
    }
  };

  // ---------------------------------------------------------------- personalización directa (CU_17), con guardado automático
  const puedeEditar = !!cuenta?.personalizar_pantalla && ancho === "lg"; // en pantallas angostas la grilla es de 1 columna
  const persistir = async (p: Casilla[]) => {
    if (clave(p) === ultimaGuardada.current) return;
    ultimaGuardada.current = clave(p);
    anterior.current = p;
    try {
      await api.guardarPantalla(p);
      setPersonalizada(true);
      avisar("Disposición guardada.", 1800);
    } catch (e) { avisar(e instanceof Error ? e.message : "No se pudo guardar la disposición."); }
  };
  const aCasillas = (l: Layout[]) => l.map(({ i, x, y, w, h }) => ({ i, x, y, w, h }));
  const excede = (p: Casilla[]) => p.some((c) => c.y + c.h > FILAS);
  const alCambiar = (actual: Layout[]) => {
    const p = aCasillas(actual);
    const solapa = p.some((a, k) => p.some((b, m) => m > k && a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h));
    if (ancho === "lg" && !excede(p) && !solapa) setPantalla(p); // nunca se acepta una disposición que salga de la pantalla o se superponga
  };
  // Los recuadros pueden pasar por encima de otros mientras se arrastran (nada se empuja).
  // Al soltar: en espacio libre, queda ahí; sobre otro, se intercambian si cada uno cabe en el lugar del otro.
  const area = (a: { x: number; y: number; w: number; h: number }, b: Casilla) =>
    Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
  const tocados = (item: Layout, p: Casilla[]) => p.filter((c) => c.i !== item.i && area(item, c) > 0);
  /** ¿La disposición es válida? Dentro de la grilla, sin superposiciones y respetando los mínimos. */
  const valida = (q: Casilla[]) => q.every((c, k) =>
    c.x >= 0 && c.y >= 0 && c.x + c.w <= 12 && c.y + c.h <= FILAS &&
    c.w >= (MINIMO[c.i]?.[0] ?? 2) && c.h >= (MINIMO[c.i]?.[1] ?? 6) &&
    q.every((d, m) => m <= k || area(c, d) === 0));

  /** Nueva disposición si el recuadro arrastrado se suelta sobre otro: reordena una fila o columna de recuadros
   *  (cada uno conserva su tamaño) o, si no comparten fila ni columna, intercambia sus lugares. */
  const reordenar = (item: Layout): { q: Casilla[]; destino: Casilla } | null => {
    const previa = anterior.current;
    const base = previa.find((c) => c.i === item.i);
    const destino = previa.filter((c) => c.i !== item.i).sort((a, b) => area(item, b) - area(item, a))[0];
    if (!base || !destino || area(item, destino) === 0) return null;
    const intentos: Casilla[][] = [];
    const recolocar = (grupo: Casilla[], eje: "x" | "y") => {
      const tam = eje === "x" ? "w" : "h";
      const orden = [...grupo].sort((a, b) => a[eje] - b[eje]).filter((c) => c.i !== base.i);
      const k = orden.findIndex((c) => c.i === destino.i);
      orden.splice(item[eje] > base[eje] ? k + 1 : k, 0, base);
      let cursor = Math.min(...grupo.map((c) => c[eje]));
      const nuevo = new Map(orden.map((c) => { const r = { ...c, [eje]: cursor }; cursor += c[tam]; return [c.i, r] as const; }));
      return previa.map((c) => nuevo.get(c.i) ?? c);
    };
    // 1) misma fila: recuadros de igual alto en la misma franja
    if (destino.y === base.y && destino.h === base.h) intentos.push(recolocar(previa.filter((c) => c.y === base.y && c.h === base.h), "x"));
    // 2) misma columna: recuadros de igual ancho alineados
    if (destino.x === base.x && destino.w === base.w) intentos.push(recolocar(previa.filter((c) => c.x === base.x && c.w === base.w), "y"));
    // 3) intercambio de lugares y tamaños
    intentos.push(previa.map((c) =>
      c.i === base.i ? { ...c, x: destino.x, y: destino.y, w: destino.w, h: destino.h }
        : c.i === destino.i ? { ...c, x: base.x, y: base.y, w: base.w, h: base.h } : c));
    const q = intentos.find(valida);
    return q ? { q, destino } : null;
  };

  // vista previa en vivo: los demás recuadros se mueven a su lugar futuro mientras se arrastra
  const vistaPrevia = (q: Casilla[] | null, arrastrado: string) => {
    const grilla = document.querySelector(".grilla") as HTMLElement | null;
    if (!grilla) return;
    const colW = (grilla.clientWidth - 2 * 24 - 11 * MARGEN) / 12;
    const pos = (c: Casilla) => ({
      transform: `translate(${Math.round(c.x * (colW + MARGEN) + 24)}px, ${Math.round(c.y * (altoFila + MARGEN) + RELLENO)}px)`,
      width: `${Math.round(c.w * colW + (c.w - 1) * MARGEN)}px`, height: `${Math.round(c.h * altoFila + (c.h - 1) * MARGEN)}px`,
    });
    for (const c of q ?? anterior.current) {
      if (c.i === arrastrado) continue;
      const el = grilla.querySelector(`.modulo-${c.i}`)?.closest(".react-grid-item") as HTMLElement | null;
      if (el) Object.assign(el.style, pos(c));
    }
  };

  const deshacer = (mensaje: string) => {
    setPantalla(anterior.current);
    setVersion((v) => v + 1);
    avisar(mensaje);
  };
  const alMover = (actual: Layout[], _viejo: Layout, item: Layout) => {
    if (!item || !tocados(item, aCasillas(actual)).length) { setDesborde(null); vistaPrevia(null, item?.i ?? ""); return; }
    const r = reordenar(item);
    vistaPrevia(r?.q ?? null, item.i);
    setDesborde(r ? `Suelta para reordenar con «${nombreDe(r.destino.i)}»` : "Aquí no cabe: suelta en un espacio libre o sobre otro recuadro");
  };
  const alSoltar = (actual: Layout[], _viejo: Layout, item: Layout) => {
    const p = aCasillas(actual);
    setDesborde(null);
    if (item && !tocados(item, p).length && !excede(p)) { setPantalla(p); persistir(p); return; }
    const r = item ? reordenar(item) : null;
    if (!r) { deshacer("Ahí no cabe sin superponerse: se dejó donde estaba."); return; }
    setPantalla(r.q);
    setVersion((v) => v + 1);
    persistir(r.q);
  };
  const alRedimensionar = (actual: Layout[], _viejo: Layout, item: Layout) => {
    const t = item ? tocados(item, aCasillas(actual)) : [];
    setDesborde(t.length ? `Se superpone con «${nombreDe(t[0].i)}»: achica primero ese recuadro` : null);
  };
  const alSoltarTamano = (actual: Layout[], _viejo: Layout, item: Layout) => {
    const p = aCasillas(actual);
    setDesborde(null);
    if ((item && tocados(item, p).length) || excede(p)) { deshacer("Ese tamaño se superponía con otro recuadro: se deshizo."); return; }
    setPantalla(p); persistir(p);
  };
  const agregar = (codigo: string) => {
    const p = ubicar(pantalla, codigo, TAMANO[codigo] ?? [4, 10], MINIMO[codigo] ?? [2, 6]);
    setMenu(false);
    if (!p) { avisar("No hay espacio para otro widget: achica o quita un recuadro primero."); return; }
    setPantalla(p); persistir(p);
  };
  const quitar = (codigo: string) => {
    if (pantalla.length <= 1) { avisar("La pantalla debe tener al menos un módulo."); return; }
    const p = pantalla.filter((c) => c.i !== codigo);
    setPantalla(p); persistir(p);
  };
  const restablecer = async () => {
    const r = await api.restablecerPantalla();
    setPantalla(r.distribucion); setPersonalizada(false); setMenu(false); ultimaGuardada.current = clave(r.distribucion); anterior.current = r.distribucion;
    avisar("Se restableció la disposición por defecto.", 2500);
  };

  const nombreDe = (c: string) => catalogo.find((w) => w.codigo === c)?.nombre ?? c;
  const contenido = (codigo: string) => {
    switch (codigo) {
      case "grafico": return <ModuloGrafico cuenta={cuenta} seguidos={seguidos} sel={sel} setSel={setSel} periodo={periodo} setPeriodo={setPeriodo}
        ficha={ficha} serie={serie} senal={senal} tema={tema} alternarSeguir={alternarSeguir} />;
      case "noticias": return <ModuloNoticias sel={sel} setSel={setSel} recarga={seguidos.length} />;
      case "referencias": return <ModuloReferencias refs={refs} mercado={mercado} setSel={setSel} />;
      case "cotizacion": return <WidgetCotizacion ficha={ficha} />;
      case "seguimiento": return <WidgetSeguimiento seguidos={seguidos} sel={sel} setSel={setSel} />;
      case "comparacion": return <WidgetComparacion seguidos={seguidos} />;
      case "mapa_calor": return <WidgetMapaCalor mercado={mercado} setSel={setSel} />;
      case "macro": return <WidgetMacro macro={macro} />;
      case "alertas": return <WidgetAlertas notifs={notifs} setSel={setSel} />;
      default: return <div className="sub">Widget desconocido.</div>;
    }
  };
  const sinLeer = notifs.filter((n) => !n.leida).length;
  const disponibles = catalogo.filter((w) => !presentes.has(w.codigo));

  return (
    <>
      <header className="top">
        <div className="logo"><Logo />{NOMBRE}</div>
        <nav className="nav">
          {([["inicio", "Inicio"], ["mercado", "Mercado"], ["noticias", "Noticias"], ["relaciones", "Relaciones"]] as const).map(([v, t]) =>
            v === "mercado"
              ? <a key={v} className="off" title="Fuera del alcance del prototipo">{t}</a>
              : <a key={v} href={v === "inicio" ? "#" : `#/${v}`} className={vista === v ? "on" : ""} aria-current={vista === v ? "page" : undefined}
                  onClick={(e) => { e.preventDefault(); ir(v); }}>{t}</a>)}
        </nav>
        <Buscador alElegir={alBuscar} />
        <div className="right">
          {vista === "inicio" && <div className="info menu-widgets" ref={menuRef}>
            <button className="btn chico-top" onClick={() => setMenu(!menu)} aria-expanded={menu} title="Agregar widgets a la pantalla">▦ Widgets</button>
            {menu && (
              <div className="info-panel" role="menu" aria-label="Widgets">
                {!cuenta?.personalizar_pantalla ? (
                  <p>Agregar widgets y ordenar la pantalla está disponible en el plan Pro.</p>
                ) : ancho !== "lg" ? (
                  <p>Para personalizar la pantalla, usa una ventana más ancha.</p>
                ) : (
                  <>
                    <b>Agregar a la pantalla</b>
                    {disponibles.map((w) => <button key={w.codigo} className="menu-item" role="menuitem" onClick={() => agregar(w.codigo)}>＋ {w.nombre}</button>)}
                    {disponibles.length === 0 && <p>Todos los widgets ya están en la pantalla.</p>}
                    <p className="menu-ayuda">Pasa el cursor sobre un recuadro: ⠿ para moverlo, la esquina inferior derecha para cambiar su tamaño y ✕ para quitarlo. Los cambios se guardan solos.</p>
                    <button className="menu-item secundario" role="menuitem" onClick={restablecer} disabled={!personalizada}>↺ Restablecer disposición por defecto</button>
                  </>
                )}
              </div>
            )}
          </div>}
          {cuenta && <span className="badge">Plan {cuenta.plan}</span>}
          <div className="info" ref={infoRef}>
            <button className="ico" onClick={() => setInfo(!info)} aria-expanded={info} aria-label="Acerca de los datos" title="Acerca de los datos"><b className="icono-i">i</b></button>
            {info && (
              <div className="info-panel" role="dialog" aria-label="Acerca de los datos">
                <b>Prototipo de la plataforma</b>
                <p>Datos reales al 19-11-2026: precios de Yahoo Finanzas, noticias de Google News clasificadas por el modelo de sentimiento e indicadores de mindicador.cl.</p>
                <p>Usuario de demostración, plan {cuenta?.plan ?? "—"}{personalizada ? ", con disposición personalizada" : ""}.</p>
              </div>
            )}
          </div>
          {cuenta?.alertas && <span className="ico campana" title={`${sinLeer} notificaciones sin leer`}>🔔{sinLeer > 0 && <span className="dot">{sinLeer}</span>}</span>}
          <button className="ico" onClick={() => setTema(aplicarTema(tema === "dark" ? "light" : "dark"))} aria-label="Cambiar tema" title="Cambiar tema claro/oscuro">{tema === "dark" ? "☀" : "☾"}</button>
          <div className="av" title={cuenta?.nombre}>UD</div>
        </div>
      </header>

      {vista === "noticias" && <PaginaNoticias activo={activoNoticias} quitarActivo={() => setActivoNoticias(null)} abrir={setNoticiaAbierta} />}
      {vista === "relaciones" && <PaginaRelaciones sel={sel} seguidos={seguidos} setSel={setSel} verEnInicio={verEnInicio} abrirNoticia={setNoticiaAbierta} />}
      {vista === "inicio" && <main className={`lienzo ${desborde ? "desborde" : ""}`} data-aviso={desborde ?? ""}>
      <Grilla
        key={version}
        className={`grilla ${puedeEditar ? "editable" : ""}`}
        layouts={{ lg: conMinimos(pantalla) }}
        breakpoints={{ lg: 760, sm: 0 }}
        cols={{ lg: 12, sm: 1 }}
        rowHeight={ancho === "lg" ? altoFila : 24}
        maxRows={ancho === "lg" ? FILAS : Infinity}
        margin={[MARGEN, MARGEN]}
        containerPadding={[24, RELLENO]}
        isDraggable={puedeEditar}
        isResizable={puedeEditar}
        draggableHandle=".asa"
        onLayoutChange={alCambiar}
        onDrag={alMover}
        onResize={alRedimensionar}
        onDragStop={alSoltar}
        onResizeStop={alSoltarTamano}
        compactType={null}
        allowOverlap
        onBreakpointChange={(bp) => setAncho(bp)}
      >
        {pantalla.map((c) => (
          <section key={c.i} className={`card modulo modulo-${c.i}`} aria-label={nombreDe(c.i)}>
            {puedeEditar && (
              <>
                <span className="asa" title={`Arrastrar para mover: ${nombreDe(c.i)}`} aria-label={`Mover ${nombreDe(c.i)}`}>⠿</span>
                <button className="quitar" onMouseDown={(e) => e.stopPropagation()} onClick={() => quitar(c.i)} title={`Quitar ${nombreDe(c.i)}`} aria-label={`Quitar ${nombreDe(c.i)}`}>✕</button>
              </>
            )}
            <div className="modulo-cuerpo">{contenido(c.i)}</div>
          </section>
        ))}
      </Grilla>
      </main>}

      {noticiaAbierta !== null && <DetalleNoticia id={noticiaAbierta} alCerrar={cerrarNoticia} alVerActivo={verEnInicio} />}
      {aviso && <div className="toast" role="status">{aviso}</div>}
    </>
  );
}
