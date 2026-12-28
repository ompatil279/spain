import { Download } from "lucide-react";
import { Arm, arms, Pair, fmt, clock } from "./model";
export default function Timeline({
  pair,
  second,
  seek,
  exportPair,
}: {
  pair?: Pair;
  second: number;
  seek: (n: number) => void;
  exportPair?: () => void;
}) {
  const value = (arm: Arm, t: number) =>
    pair?.[arm].frames[t - 1]?.metrics.queue_m;
  const xs = Array.from({ length: 60 }, (_, i) => i + 6);
  const top = Math.max(
    10,
    Math.ceil(
      Math.max(...arms.flatMap((a) => xs.map((t) => value(a, t) ?? 0))) / 10,
    ) * 10,
  );
  const data = arms.some((a) => xs.some((t) => value(a, t) != null));
  return (
    <section className="timeline" aria-label="Comparison timeline">
      <div className="row">
        <h2>
          Queue length <small>m</small>
        </h2>
        <div className="legend">
          {arms.map((a) => (
            <span key={a} className={a}>
              <i />
              {a === "baseline" ? "Baseline" : "Lane closed"}{" "}
              <b>{fmt(value(a, second), 1)}</b>
            </span>
          ))}
        </div>
        <button className="export" disabled={!exportPair} onClick={exportPair}>
          <Download size={16} />
          Export JSON
        </button>
      </div>
      <div className="plot">
        {[top, top / 2, 0].map((n, i) => (
          <div className="grid" key={n} style={{ top: i * 50 + "%" }}>
            <span>{n}</span>
          </div>
        ))}
        <svg
          viewBox="0 0 590 100"
          preserveAspectRatio="none"
          aria-label="Queue by simulation second"
        >
          {arms.map((a) => (
            <path
              key={a}
              d={xs
                .map((t, i) => {
                  const v = value(a, t);
                  return v == null
                    ? ""
                    : (value(a, t - 1) == null ? "M" : "L") +
                        i * 10 +
                        " " +
                        (100 - (100 * v) / top);
                })
                .join(" ")}
              fill="none"
              vectorEffect="non-scaling-stroke"
              strokeWidth="2.5"
              stroke={a === "baseline" ? "#2462d5" : "#b86628"}
              strokeDasharray={a === "closure" ? "6 4" : undefined}
            />
          ))}
        </svg>
        {[6, 15, 25, 35, 45, 55, 65].map((t) => (
          <span
            className="axis"
            key={t}
            style={{ left: (100 * (t - 6)) / 59 + "%" }}
          >
            {clock(t)}
          </span>
        ))}
        {data ? (
          <>
            <div
              className="cursor"
              style={{ left: (100 * (second - 6)) / 59 + "%" }}
            />
            <input
              type="range"
              min={6}
              max={65}
              value={second}
              onChange={(e) => seek(+e.target.value)}
              aria-label="Review second"
            />
          </>
        ) : (
          <p>Waiting for measurement frames</p>
        )}
      </div>
    </section>
  );
}
