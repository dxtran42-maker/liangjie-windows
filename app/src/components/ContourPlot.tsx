import { TONE_TEMPLATES } from "../services/pitch";

/** Your pitch line (ink) over the expected tone shape (dashed tone colour). */
export function ContourPlot({ shape, expected, width = 360, height = 170 }: { shape: number[] | null; expected: 1 | 2 | 3 | 4; width?: number; height?: number }) {
  const pad = 16;
  const y = (semi: number) => height / 2 - (Math.max(-6, Math.min(6, semi)) / 6) * (height / 2 - pad);
  const x = (i: number, n: number) => pad + (i / (n - 1)) * (width - 2 * pad);
  const path = (values: number[]) => values.map((v, i) => `${i ? "L" : "M"}${x(i, values.length).toFixed(1)} ${y(v).toFixed(1)}`).join(" ");
  return (
    <svg className="contour" width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img"
      aria-label={shape ? "Your pitch compared with the tone's shape" : "The tone's shape"}>
      {[-4, 0, 4].map((s) => (
        <line key={s} x1={pad} x2={width - pad} y1={y(s)} y2={y(s)} stroke="var(--ink-faint)" strokeDasharray={s ? "2 4" : undefined} />
      ))}
      <path d={path(TONE_TEMPLATES[expected])} fill="none" stroke={`var(--tone-${expected})`} strokeWidth="10" strokeLinecap="round" strokeLinejoin="round" opacity="0.28" />
      {shape && <path d={path(shape)} fill="none" stroke="var(--ink)" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />}
    </svg>
  );
}
