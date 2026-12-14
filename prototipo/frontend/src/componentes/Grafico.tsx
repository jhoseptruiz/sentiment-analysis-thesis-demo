// Módulo 1: gráfico de precios con marcas de noticias (CU_08, RF-07 y RF-08).
import { useEffect, useRef, useState } from "react";
import { createChart, ColorType, type IChartApi, type ISeriesApi, type SeriesMarker, type Time } from "lightweight-charts";
import type { Marca, Precio } from "../api";
import { NOMBRE_CLASE, SIMBOLO, fechaCorta, num } from "../formato";

function color(v: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(v).trim();
}

/** Color de la paleta con transparencia (para el degradado del área). */
function alfa(v: string, a: number): string {
  const h = color(v).replace("#", "");
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
  return `rgba(${r}, ${g}, ${b}, ${a})`;
}

interface Props { precios: Precio[]; marcas: Marca[]; tema: string }

export function Grafico({ precios, marcas, tema }: Props) {
  const caja = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const serie = useRef<ISeriesApi<"Area"> | null>(null);
  const [foco, setFoco] = useState<{ precio?: Precio; marca?: Marca } | null>(null);

  // crear el gráfico (se recrea al cambiar de tema para tomar los colores)
  useEffect(() => {
    if (!caja.current) return;
    const c = createChart(caja.current, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: "transparent" }, textColor: color("--tx2"), fontFamily: "Inter, system-ui, sans-serif", attributionLogo: true },
      grid: { vertLines: { visible: false }, horzLines: { color: color("--bd") } },
      rightPriceScale: { borderVisible: false },
      timeScale: { borderVisible: false, fixLeftEdge: true, fixRightEdge: true },
      crosshair: { horzLine: { visible: false, labelVisible: false } },
      localization: { locale: "es-CL", priceFormatter: (p: number) => num(p, p >= 1000 ? 0 : 2) },
    });
    const s = c.addAreaSeries({
      lineColor: color("--pr"), topColor: alfa("--pr", 0.22), bottomColor: alfa("--pr", 0), lineWidth: 2,
      priceLineVisible: false, lastValueVisible: true,
    });
    chart.current = c;
    serie.current = s;
    // al cambiar el tamaño del recuadro, volver a mostrar el período completo
    const ro = new ResizeObserver(() => requestAnimationFrame(() => chart.current?.timeScale().fitContent()));
    ro.observe(caja.current);
    return () => { ro.disconnect(); c.remove(); chart.current = null; serie.current = null; };
  }, [tema]);

  // datos y marcas
  useEffect(() => {
    const s = serie.current, c = chart.current;
    if (!s || !c) return;
    s.setData(precios.map((p) => ({ time: p.fecha as Time, value: p.cierre })));
    const col = { positiva: color("--pos"), negativa: color("--neg"), neutra: color("--neu") };
    const enSerie = new Set(precios.map((p) => p.fecha));
    const mk: SeriesMarker<Time>[] = marcas.filter((m) => enSerie.has(m.fecha)).map((m) => ({
      time: m.fecha as Time,
      position: m.clase === "negativa" ? "aboveBar" : "belowBar",
      shape: m.clase === "positiva" ? "arrowUp" : m.clase === "negativa" ? "arrowDown" : "circle",
      color: col[m.clase],
      size: m.clase === "neutra" ? 0.6 : 1,
    }));
    s.setMarkers(mk);
    c.timeScale().fitContent();
    const porFecha = new Map(marcas.map((m) => [m.fecha, m]));
    const porPrecio = new Map(precios.map((p) => [p.fecha, p]));
    const mover = (param: { time?: Time }) => {
      if (!param.time) { setFoco(null); return; }
      const f = String(param.time);
      setFoco({ precio: porPrecio.get(f), marca: porFecha.get(f) });
    };
    c.subscribeCrosshairMove(mover);
    return () => c.unsubscribeCrosshairMove(mover);
  }, [precios, marcas, tema]);

  return (
    <div className="grafico">
      <div ref={caja} className="grafico-lienzo" aria-label="Gráfico de precios con marcas de noticias" />
      {foco?.precio && (
        <div className="grafico-foco">
          <div className="grafico-foco-cab">
            <b>{fechaCorta(foco.precio.fecha)}</b>
            <span className="num">cierre {num(foco.precio.cierre, foco.precio.cierre >= 1000 ? 0 : 2)}</span>
          </div>
          {foco.marca ? (
            <ul>
              {foco.marca.titulares.slice(0, 3).map((t, i) => (
                <li key={i}><span className={`s ${t.clase.slice(0, 3)}`}>{SIMBOLO[t.clase]} {NOMBRE_CLASE[t.clase]}</span> {t.titulo}</li>
              ))}
              {Object.values(foco.marca.conteo).reduce((a, b) => a + b, 0) > Math.min(3, foco.marca.titulares.length) && (
                <li className="sub">y {Object.values(foco.marca.conteo).reduce((a, b) => a + b, 0) - Math.min(3, foco.marca.titulares.length)} noticias más</li>
              )}
            </ul>
          ) : <div className="sub">Sin noticias relevantes esta jornada.</div>}
        </div>
      )}
    </div>
  );
}
