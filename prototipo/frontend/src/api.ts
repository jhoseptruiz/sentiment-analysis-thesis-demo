// Cliente de la API (/api/v1). Tipos según la Sección 6.1 del informe.

export type Clase = "positiva" | "neutra" | "negativa";

export interface Cuenta { nombre: string; plan: string; max_activos: number; historial_dias: number | null; personalizar_pantalla: boolean; alertas: boolean; mapa_relaciones: boolean }
export interface ActivoBreve { simbolo: string; nombre: string; sector: string; seguido?: boolean }
export interface Ficha extends ActivoBreve { seguido: boolean; cierre: number; fecha: string; variacion: number | null; apertura: number; maximo: number; minimo: number; volumen: number }
export interface Resumen extends ActivoBreve { cierre: number; fecha: string; variacion: number; senal: number | null }
export interface Widget { codigo: string; nombre: string; por_defecto: boolean }
export interface Casilla { i: string; x: number; y: number; w: number; h: number }
export interface Pantalla { personalizada: boolean; distribucion: Casilla[] }
export interface Notificacion { id: number; fecha: string; leida: boolean; condicion: "noticia" | "cambio_signo"; simbolo: string; titulo: string | null; clase: Clase | null; senal: number | null }
export interface Precio { fecha: string; apertura: number; maximo: number; minimo: number; cierre: number; volumen: number }
export interface Marca { fecha: string; clase: Clase; conteo: Record<Clase, number>; titulares: { titulo: string; clase: Clase; fuente: string }[] }
export interface Serie { simbolo: string; periodo: string; precios: Precio[]; marcas: Marca[] }
export interface Senal { simbolo: string; fecha: string; indicador: string; w1: number; w2: number; sentimiento: number; tecnico: number; valor: number; n_eventos: number; aviso: string }
export type Impacto = "alto" | "medio" | "bajo" | null;
export interface Noticia { id: number; titulo: string; url: string; publicada_en: string; fuente: string; simbolo: string; empresa: string; sector: string; clase: Clase; confianza: number; impacto: Impacto }
export interface FiltroNoticias { seguidos?: boolean; clase?: Clase; sector?: string; texto?: string; activo?: string; limite?: number; desde?: number }
export interface Vinculo { simbolo: string; nombre: string; sector: string; jornada: string; clase: Clase | "no_relevante"; confianza: number; modelo: string | null; version: string | null; impacto: Impacto }
export interface NoticiaBreve { id: number; titulo: string; publicada_en: string; fuente: string; clase?: Clase }
export interface DetalleNoticia { id: number; titulo: string; url: string; publicada_en: string; fuente: string; activos: Vinculo[]; mencionadas: string[]; otras: NoticiaBreve[] }
export type TipoRelacion = "controlador" | "filial" | "grupo_economico" | "proveedor" | "cliente" | "competidor" | "aparicion_conjunta";
/** Empresa del mapa; si es del catálogo trae su cotización, señal y la correlación de sus retornos con el activo central. */
export interface Empresa {
  id: number; nombre: string; simbolo: string | null; sector: string | null;
  cierre?: number; fecha?: string; variacion?: number; senal?: number | null; sentimiento?: number | null; n_eventos?: number | null;
  correlacion: number | null;
}
export type Tono = Record<Clase | "no_relevante", number>;
/** Rol de la empresa relacionada respecto del activo central. */
export type Rol = "proveedor" | "cliente" | "competidor" | "controlador" | "filial" | "grupo" | "conjunta";
export interface Relacion {
  id: number; origen_id: number; destino_id: number; tipo: TipoRelacion; fuente: "cmf" | "gleif" | "noticias" | "llm"; respaldo: string; actualizada_en: string;
  estado: "publicada" | "propuesta"; rol: Rol;
  noticias?: number; titulares?: NoticiaBreve[]; ultima?: string | null; tono?: Tono;
}
export interface Vinculo { empresa: Empresa; relaciones: Relacion[]; grupo: "proveedores" | "clientes" | "competencia" | "propiedad"; mismo_sector: boolean }
export interface Mapa { centro: Empresa; vinculos: Vinculo[]; parametros: { ventana_dias: number; umbral: number; jornadas_correlacion: number; solo_conjunta: number } }
export interface Referencia { codigo: string; nombre: string; unidad: string; grupo: "indice" | "divisa" | "materia_prima" | "macro"; fuente: string; valor: number; fecha: string; variacion: number; serie: number[] }

/** Error con el plan que habilita la función (respuesta 403 de la API). */
export class ErrorPlan extends Error {
  constructor(mensaje: string, public planRequerido: string) { super(mensaje); }
}

async function pedir<T>(ruta: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`/api/v1${ruta}`, { headers: { "Content-Type": "application/json" }, ...init });
  if (r.status === 403) {
    const e = await r.json();
    throw new ErrorPlan(e.detail, e.plan_requerido);
  }
  if (!r.ok) throw new Error(`Error ${r.status} en ${ruta}`);
  return r.json() as Promise<T>;
}

export const api = {
  cuenta: () => pedir<Cuenta>("/cuenta"),
  buscar: (q: string) => pedir<ActivoBreve[]>(`/activos?q=${encodeURIComponent(q)}&limite=8`),
  ficha: (s: string) => pedir<Ficha>(`/activos/${s}`),
  precios: (s: string, periodo: string) => pedir<Serie>(`/activos/${s}/precios?periodo=${periodo}`),
  senal: (s: string) => pedir<Senal>(`/activos/${s}/senal`),
  noticias: (clase?: Clase) => pedir<Noticia[]>(`/noticias?limite=30${clase ? `&clase=${clase}` : ""}`),
  feed: (f: FiltroNoticias) => {
    const p = new URLSearchParams({ limite: String(f.limite ?? 40), desde: String(f.desde ?? 0), seguidos: String(!!f.seguidos) });
    if (f.clase) p.set("clase", f.clase);
    if (f.sector) p.set("sector", f.sector);
    if (f.texto?.trim()) p.set("texto", f.texto.trim());
    if (f.activo) p.set("activo", f.activo);
    return pedir<Noticia[]>(`/noticias?${p}`);
  },
  noticia: (id: number) => pedir<DetalleNoticia>(`/noticias/${id}`),
  relaciones: (s: string) => pedir<Mapa>(`/activos/${s}/relaciones`),
  referencias: () => pedir<Referencia[]>("/referencias"),
  seguimiento: () => pedir<Resumen[]>("/seguimiento"),
  mercado: () => pedir<Resumen[]>("/mercado"),
  macro: () => pedir<Referencia[]>("/referencias?codigos=UF,IPC,TPM"),
  widgets: () => pedir<Widget[]>("/widgets"),
  pantalla: () => pedir<Pantalla>("/pantalla"),
  guardarPantalla: (distribucion: Casilla[]) => pedir<Pantalla>("/pantalla", { method: "PUT", body: JSON.stringify({ distribucion }) }),
  restablecerPantalla: () => pedir<Pantalla>("/pantalla", { method: "DELETE" }),
  notificaciones: () => pedir<Notificacion[]>("/notificaciones?limite=12"),
  seguir: (simbolo: string) => pedir<unknown>("/seguimiento", { method: "POST", body: JSON.stringify({ simbolo }) }),
  dejarDeSeguir: (simbolo: string) => pedir<unknown>(`/seguimiento/${simbolo}`, { method: "DELETE" }),
};
