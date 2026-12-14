// Página de noticias (CU_10): feed filtrable por alcance, sentimiento, sector y texto; detalle en CU_09.
import { useEffect, useMemo, useState } from "react";
import { api, type Clase, type Noticia } from "../api";
import { EtiquetaClase } from "../componentes/DetalleNoticia";
import { NOMBRE_CLASE, SIMBOLO, fechaHora } from "../formato";

const POR_PAGINA = 40;

interface Props { activo: string | null; quitarActivo: () => void; abrir: (id: number) => void }

export function PaginaNoticias({ activo, quitarActivo, abrir }: Props) {
  const [seguidos, setSeguidos] = useState(false);
  const [clase, setClase] = useState<Clase | undefined>();
  const [sector, setSector] = useState<string | undefined>();
  const [texto, setTexto] = useState("");
  const [buscado, setBuscado] = useState("");
  const [sectores, setSectores] = useState<string[]>([]);
  const [lista, setLista] = useState<Noticia[]>([]);
  const [cargando, setCargando] = useState(true);
  const [hayMas, setHayMas] = useState(false);

  useEffect(() => { api.mercado().then((m) => setSectores([...new Set(m.map((a) => a.sector))].sort())); }, []);
  useEffect(() => { const t = setTimeout(() => setBuscado(texto), 300); return () => clearTimeout(t); }, [texto]);

  const filtro = useMemo(() => ({ seguidos: seguidos && !activo, clase, sector: activo ? undefined : sector, texto: buscado, activo: activo ?? undefined }),
    [seguidos, clase, sector, buscado, activo]);
  useEffect(() => {
    let vigente = true;
    setCargando(true);
    api.feed({ ...filtro, limite: POR_PAGINA }).then((l) => { if (vigente) { setLista(l); setHayMas(l.length === POR_PAGINA); setCargando(false); } });
    return () => { vigente = false; };
  }, [filtro]);
  const masNoticias = async () => {
    const l = await api.feed({ ...filtro, limite: POR_PAGINA, desde: lista.length });
    setLista((v) => [...v, ...l]); setHayMas(l.length === POR_PAGINA);
  };

  // destacados: las seis más recientes de empresas distintas; el resto va a la tabla
  const destacadas: Noticia[] = [];
  for (const n of lista) {
    if (destacadas.length < 6 && !destacadas.some((d) => d.simbolo === n.simbolo)) destacadas.push(n);
  }
  const resto = lista.filter((n) => !destacadas.includes(n));
  const alternar = <T,>(v: T | undefined, x: T, set: (y: T | undefined) => void) => set(v === x ? undefined : x);

  return (
    <main className="pagina">
      <div className="pag-cab">
        <div className="pag-titulo"><h1>Noticias en español</h1><span className="sub">· clasificadas por relevancia y sentimiento</span></div>
        <input className="filtro-texto" value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Buscar en los titulares…" aria-label="Buscar en los titulares" />
      </div>
      <div className="chips pag-filtros">
        {activo ? (
          <button className="chip on" onClick={quitarActivo} title="Quitar el filtro de activo">{activo} ✕</button>
        ) : (
          <>
            <button className={`chip ${!seguidos ? "on" : ""}`} onClick={() => setSeguidos(false)}>Todas</button>
            <button className={`chip ${seguidos ? "on" : ""}`} onClick={() => setSeguidos(true)}>★ Mis activos</button>
          </>
        )}
        <span className="chips-sep" />
        {(["positiva", "negativa", "neutra"] as Clase[]).map((c) => (
          <button key={c} className={`chip ${clase === c ? "on" : ""}`} onClick={() => alternar(clase, c, setClase)}>{SIMBOLO[c]} {NOMBRE_CLASE[c]}s</button>
        ))}
        {!activo && <span className="chips-sep" />}
        {!activo && sectores.map((s) => (
          <button key={s} className={`chip ${sector === s ? "on" : ""}`} onClick={() => alternar(sector, s, setSector)}>{s}</button>
        ))}
      </div>

      {cargando && <p className="sub">Cargando noticias…</p>}
      {!cargando && lista.length === 0 && <div className="card vacio">No hay noticias con estos filtros.</div>}
      {destacadas.length > 0 && (
        <>
          <h2 className="h pag-sec">Titulares destacados</h2>
          <div className="destacadas">
            {destacadas.map((n) => (
              <article key={`${n.id}-${n.simbolo}`} className="card destacada" onClick={() => abrir(n.id)} tabIndex={0} onKeyDown={(e) => e.key === "Enter" && abrir(n.id)}>
                <div className="fila-entre"><span className="meta"><span className="emp">{n.simbolo}</span><span>{fechaHora(n.publicada_en)}</span></span><EtiquetaClase clase={n.clase} /></div>
                <div className="destacada-t">{n.titulo}</div>
                <div className="meta"><span className="corta">{n.fuente}</span><span>· confianza {Math.round(n.confianza * 100)} %</span>{n.impacto && <span>· impacto <b>{n.impacto}</b></span>}</div>
              </article>
            ))}
          </div>
        </>
      )}
      {resto.length > 0 && (
        <div className="card ultimas">
          <h2 className="h">Últimas noticias</h2>
          <table className="tabla tabla-noticias">
            <tbody>
              {resto.map((n) => (
                <tr key={`${n.id}-${n.simbolo}`} onClick={() => abrir(n.id)}>
                  <td className="c-emp"><span className="emp">{n.simbolo}</span></td>
                  <td className="c-tit">{n.titulo}</td>
                  <td className="c-cla"><EtiquetaClase clase={n.clase} /></td>
                  <td className="c-imp sub">{n.impacto ? `impacto ${n.impacto}` : "impacto s/d"}</td>
                  <td className="c-fue sub">{n.fuente}</td>
                  <td className="c-fec sub num">{fechaHora(n.publicada_en)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {hayMas && <button className="btn mas" onClick={masNoticias}>Cargar más noticias</button>}
        </div>
      )}
    </main>
  );
}
