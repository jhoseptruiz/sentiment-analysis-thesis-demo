// Formato chileno: punto de miles, coma decimal y signo menos tipográfico.

export function num(x: number, dec = 2, signo = false): string {
  const s = new Intl.NumberFormat("es-CL", { minimumFractionDigits: dec, maximumFractionDigits: dec }).format(Math.abs(x));
  const pref = x < 0 ? "−" : signo && x > 0 ? "+" : "";
  return pref + s;
}

export function pct(x: number, dec = 2): string {
  return `${num(Math.abs(x), dec)} %`;
}

export function fechaCorta(iso: string): string {
  const [, m, d] = iso.slice(0, 10).split("-");
  return `${d}-${m}`;
}

export function fechaHora(iso: string): string {
  const f = new Date(iso);
  const p = new Intl.DateTimeFormat("es-CL", { timeZone: "America/Santiago", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false }).formatToParts(f);
  const v = (t: string) => p.find((x) => x.type === t)?.value ?? "";
  return `${v("day")}-${v("month")} ${v("hour")}:${v("minute")}`;
}

export const SIMBOLO: Record<string, string> = { positiva: "▲", negativa: "▼", neutra: "●" };
export const NOMBRE_CLASE: Record<string, string> = { positiva: "Positiva", negativa: "Negativa", neutra: "Neutra" };

/** Sentido de un valor en [−1, 1] para color y símbolo (RNF-10: nunca solo color). */
export function sentido(v: number): "pos" | "neg" | "neu" {
  return v > 0.05 ? "pos" : v < -0.05 ? "neg" : "neu";
}
export const SIMBOLO_SENTIDO = { pos: "▲", neg: "▼", neu: "●" } as const;
