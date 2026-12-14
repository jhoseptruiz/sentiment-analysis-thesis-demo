export function Sparkline({ valores, ancho = 200, alto = 34 }: { valores: number[]; ancho?: number; alto?: number }) {
  if (valores.length < 2) return null;
  const lo = Math.min(...valores), hi = Math.max(...valores), r = hi - lo || 1;
  const pts = valores.map((v, i) => `${((i * ancho) / (valores.length - 1)).toFixed(1)},${(alto - ((v - lo) / r) * (alto - 4) - 2).toFixed(1)}`).join(" ");
  const sube = valores[valores.length - 1] >= valores[0];
  return (
    <svg width="100%" height={alto} viewBox={`0 0 ${ancho} ${alto}`} preserveAspectRatio="none" aria-hidden="true">
      <polyline points={pts} fill="none" stroke={sube ? "var(--pos)" : "var(--neg)"} strokeWidth="1.6" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}
