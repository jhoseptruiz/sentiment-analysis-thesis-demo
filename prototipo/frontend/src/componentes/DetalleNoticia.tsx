// Detalle de una noticia (CU_09): sus activos vinculados con la clasificación en cada uno.
import { useEffect, useRef, useState } from "react";
import { api, type DetalleNoticia as Detalle } from "../api";
import { NOMBRE_CLASE, SIMBOLO, fechaCorta, fechaHora } from "../formato";

export function EtiquetaClase({ clase, confianza }: { clase: string; confianza?: number }) {
  if (clase === "no_relevante") return <span className="s neu">○ No relevante</span>;
  return <span className={`s ${clase.slice(0, 3)}`}>{SIMBOLO[clase]} {NOMBRE_CLASE[clase]}{confianza !== undefined && ` · ${Math.round(confianza * 100)} %`}</span>;
}

export function DetalleNoticia({ id, alCerrar, alVerActivo }: { id: number; alCerrar: () => void; alVerActivo: (s: string) => void }) {
  const [actual, setActual] = useState(id);
  const [d, setD] = useState<Detalle | null>(null);
  const [error, setError] = useState(false);
  const panel = useRef<HTMLElement>(null);
  useEffect(() => setActual(id), [id]);
  useEffect(() => {
    setD(null); setError(false);
    api.noticia(actual).then(setD).catch(() => setError(true));
    panel.current?.scrollTo(0, 0);
  }, [actual]);
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => { if (e.key === "Escape") alCerrar(); };
    document.addEventListener("keydown", tecla);
    return () => document.removeEventListener("keydown", tecla);
  }, [alCerrar]);

  const primero = d?.activos.find((a) => a.clase !== "no_relevante") ?? d?.activos[0];
  return (
    <div className="velo" onMouseDown={alCerrar}>
      <aside className="cajon" ref={panel} role="dialog" aria-label="Detalle de la noticia" onMouseDown={(e) => e.stopPropagation()}>
        <div className="fila-entre"><span className="sub">Detalle de la noticia</span><button className="ico" onClick={alCerrar} aria-label="Cerrar">✕</button></div>
        {error && <p className="sub">No se pudo cargar la noticia.</p>}
        {!d && !error && <p className="sub">Cargando…</p>}
        {d && (
          <>
            <h2 className="cajon-titulo">{d.titulo}</h2>
            <div className="meta"><span>{d.fuente}</span><span>· {fechaHora(d.publicada_en)}</span></div>
            <div className="cajon-acciones">
              <a className="btn" href={d.url} target="_blank" rel="noreferrer">Abrir en el medio ↗</a>
              {primero && <button className="btn pr" onClick={() => alVerActivo(primero.simbolo)}>Ver {primero.simbolo} en el gráfico</button>}
            </div>

            <h3 className="cajon-sec">Clasificación por activo</h3>
            <p className="sub">La relevancia y el sentimiento se asignan al par noticia–activo: una misma noticia puede importar a una empresa y no a otra.</p>
            <div className="vinculos">
              {d.activos.map((a) => (
                <div key={a.simbolo} className="vinculo">
                  <div className="fila-entre">
                    <span><span className="emp">{a.simbolo}</span> <span className="sub">{a.nombre} · {a.sector}</span></span>
                    <EtiquetaClase clase={a.clase} confianza={a.confianza} />
                  </div>
                  <div className="meta">
                    {a.clase !== "no_relevante" && <span>cuenta para la jornada del {fechaCorta(a.jornada)}</span>}
                    {a.impacto && <span>· impacto <b>{a.impacto}</b></span>}
                    {a.modelo && <span>· {a.modelo} ({a.version})</span>}
                  </div>
                </div>
              ))}
            </div>
            {d.mencionadas.length > 0 && (
              <p className="sub nota">El titular nombra también a {d.mencionadas.join(", ")}, sin vínculo clasificado en el prototipo.</p>
            )}

            {primero && d.otras.length > 0 && (
              <>
                <h3 className="cajon-sec">Más noticias de {primero.simbolo}</h3>
                <div className="lista-breve">
                  {d.otras.map((o) => (
                    <button key={o.id} className="breve" onClick={() => setActual(o.id)}>
                      <span className="t">{o.titulo}</span>
                      <span className="meta">{o.clase && <EtiquetaClase clase={o.clase} />}<span>{o.fuente}</span><span>· {fechaHora(o.publicada_en)}</span></span>
                    </button>
                  ))}
                </div>
              </>
            )}
            <p className="sub nota">Clasificación fuera de muestra (ventana expansiva): ningún titular fue clasificado por un modelo que lo vio al entrenar. Es información, no una recomendación de inversión.</p>
          </>
        )}
      </aside>
    </div>
  );
}
