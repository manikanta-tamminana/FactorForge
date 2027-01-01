import type { RunResult } from "../lib/api";
export function EquityChart({ points }: { points: RunResult["equity"] }) {
  if (points.length < 2)
    return (
      <p className="muted">Equity curve will appear after a completed run.</p>
    );
  const values = points.map((p) => p.nav);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const coords = values
    .map(
      (v, i) =>
        `${(i / (values.length - 1)) * 100},${100 - ((v - min) / span) * 86 - 7}`,
    )
    .join(" ");
  return (
    <figure
      className="chart"
      aria-label={`Equity curve from ${points[0].date} to ${points.at(-1)?.date}`}
    >
      <svg viewBox="0 0 100 100" role="img" aria-labelledby="curve-title">
        <title id="curve-title">Simulated portfolio value, Indian rupees</title>
        <line x1="0" y1="93" x2="100" y2="93" />
        <polyline points={coords} />
      </svg>
      <figcaption>
        <span>{points[0].date}</span>
        <span>
          ₹{min.toLocaleString("en-IN")} – ₹{max.toLocaleString("en-IN")}
        </span>
        <span>{points.at(-1)?.date}</span>
      </figcaption>
    </figure>
  );
}
