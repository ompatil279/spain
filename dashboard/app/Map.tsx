import { memo, useState, useRef, useEffect } from "react";
import { Plus, Minus, LocateFixed, Layers, Check } from "lucide-react";
import plan from "./map.json";
import { Frame } from "./model";

const path = (points: number[][]) =>
  "M" + points.map((p) => p.join(",")).join("L");
const blocks = plan.buildings.map(path).join("Z") + "Z";
const gardens = plan.parks.map(path).join("Z") + "Z";
const roads = Object.entries(plan.roads).map(([w, lines]) => ({
  w,
  d: lines.map(path).join(""),
}));
const dots = plan.trees.map(([x, y]) => "M" + x + "," + y + "h.01").join("");
const layers = ["Buildings", "Street trees", "Street names", "Vehicles"];
const Base = memo(function Base({
  visible,
  unit,
}: {
  visible: boolean[];
  unit: number;
}) {
  return (
    <>
      {visible[0] && (
        <path d={blocks} stroke="#c9c5b9" strokeWidth=".42" fill="#dfdbd0" />
      )}
      <path d={gardens} fill="#ccdbc4" />
      {roads.map((r) => (
        <path
          key={r.w}
          d={r.d}
          fill="none"
          stroke="#fffefa"
          strokeWidth={r.w}
          strokeLinecap="round"
        />
      ))}
      {visible[1] && (
        <path
          d={dots}
          stroke="#99b18b"
          fill="none"
          strokeWidth="3.5"
          strokeLinecap="round"
          opacity=".66"
        />
      )}
      {visible[2] &&
        Object.entries(plan.labels).map(([name, [x, y, angle]]) => {
          if (name.includes("Passatge") || name.includes("(")) return null;
          if (name.includes("Aragó")) {
            x = 26;
            y = -213;
          }
          return (
            <text
              key={name}
              transform={"translate(" + x + " " + y + ") rotate(" + angle + ")"}
              textAnchor="middle"
              fontSize={Math.min(7, 12 * unit)}
              fontWeight="600"
              fill="#65635f"
              stroke="#fffefa"
              strokeWidth={3 * unit}
              paintOrder="stroke"
            >
              {name}
            </text>
          );
        })}
    </>
  );
});
type Props = {
  index: number;
  select: (i: number) => void;
  frame?: Frame;
  high: boolean;
  closed: boolean;
  reset: number;
};
export default function MapView({
  index,
  select,
  frame,
  high,
  closed,
  reset,
}: Props) {
  const [visible, toggle] = useState([true, true, true, true]);
  const [menu, setMenu] = useState(false);
  const [zoom, setZoom] = useState(1);
  const [offset, pan] = useState([0, 0]);
  const [size, resize] = useState([850, 490]);
  const ref = useRef<SVGSVGElement>(null);
  const start = useRef<number[] | null>(null);
  const dragged = useRef(false);
  const unit = Math.min(1, 425 / Math.max(640, size[0])) / zoom;
  const width = size[0] * unit,
    height = size[1] * unit;
  const [x, y] = offset;
  const move = (a: number, b: number) =>
    pan([Math.max(-142, Math.min(133, a)), Math.max(-85, Math.min(200, b))]);
  function home() {
    pan([0, 0]);
    setZoom(1);
  }
  useEffect(() => {
    pan([0, 0]);
    setZoom(1);
  }, [reset]);
  useEffect(() => {
    const observer = new ResizeObserver(([e]) =>
      resize([e.contentRect.width, e.contentRect.height]),
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);
  const [lane] = plan.lanes;
  const scale = unit > 0.45 ? 50 : 25;
  return (
    <div className="map">
      <svg
        ref={ref}
        className="plan"
        tabIndex={0}
        role="group"
        aria-label="Eixample map. Pan with arrow keys, zoom with plus and minus."
        viewBox={[
          -47 + x - width / 2,
          -143 + y - height / 2,
          width,
          height,
        ].join(" ")}
        onKeyDown={(e) => {
          const dirs: Record<string, number[]> = {
            ArrowLeft: [-20, 0],
            ArrowRight: [20, 0],
            ArrowUp: [0, -20],
            ArrowDown: [0, 20],
          };
          const d = dirs[e.key];
          if (d) {
            e.preventDefault();
            move(x + d[0], y + d[1]);
          }
          if (e.key === "+") setZoom(Math.min(3, zoom * 1.3));
          if (e.key === "-") setZoom(Math.max(0.85, zoom / 1.3));
        }}
        onPointerDown={(e) => {
          dragged.current = false;
          start.current = [e.clientX, e.clientY, x, y];
        }}
        onPointerMove={(e) => {
          if (!start.current || !e.buttons) return;
          const [a, b, u, v] = start.current;
          if (Math.hypot(a - e.clientX, b - e.clientY) > 4) {
            dragged.current = true;
            e.currentTarget.setPointerCapture(e.pointerId);
            move(u + (a - e.clientX) * unit, v + (b - e.clientY) * unit);
          }
        }}
        onPointerUp={() => (start.current = null)}
        onPointerCancel={() => (start.current = null)}
      >
        <Base visible={visible} unit={unit} />
        {plan.lanes.map((l, i) => (
          <path
            key={l.id}
            d={path(l.points)}
            stroke={high ? "#e6c694" : "#b1b8bb"}
            fill="none"
            strokeWidth={2.55}
            strokeDasharray={high ? "1 0.65" : undefined}
          />
        ))}
        <path
          d={path(plan.lanes[index].points)}
          stroke="#1564e1"
          strokeWidth="4"
          fill="none"
          strokeLinecap="round"
        />
        {closed && (
          <path
            d={path(lane.points)}
            stroke="#f3a337"
            strokeWidth="2.2"
            strokeDasharray="2 2"
            fill="none"
          />
        )}
        {visible[3] &&
          Object.entries(frame?.actors || {}).map(([id, a]) => (
            <rect
              key={id}
              x="-1.6"
              y="-3"
              width="3.2"
              height="6"
              rx="1"
              fill={a.speed_mps < 0.1 ? "#bb5915" : "#203954"}
              stroke="white"
              strokeWidth=".6"
              transform={
                "translate(" +
                a.east_m +
                " " +
                -a.north_m +
                ") rotate(" +
                a.yaw +
                ")"
              }
            >
              <title>
                {id} · {a.speed_mps.toFixed(1)} m/s
              </title>
            </rect>
          ))}
        {plan.lanes.map((l, i) => (
          <path
            key={l.id}
            className="hit"
            role="button"
            aria-label={"Select lane " + i}
            tabIndex={0}
            d={path(l.points)}
            fill="none"
            stroke="transparent"
            strokeWidth="3.2"
            onClick={() => {
              if (!dragged.current) select(i);
            }}
            onKeyDown={(e) => {
              if (["Enter", " "].includes(e.key)) {
                e.preventDefault();
                select(i);
              }
            }}
          />
        ))}
        <g
          transform={
            "translate(" +
            plan.lanes[index].points[1].join(" ") +
            ") scale(" +
            unit +
            ")"
          }
          pointerEvents="none"
        >
          <circle r="14" fill="#1860de" opacity=".2" />
          <circle r="6" fill="#165ed9" stroke="white" strokeWidth="2" />
          <path d="M0 -8V-34" stroke="#175cce" strokeWidth="2" />
          <rect x="-97" y="-62" width="124" height="30" rx="6" fill="#155ed7" />
          <text
            x="-35"
            y="-42"
            textAnchor="middle"
            fill="white"
            fontSize="13"
            fontWeight="bold"
          >
            Aragó · Lane {index}
          </text>
        </g>
      </svg>
      <div className="layer">
        <button aria-expanded={menu} onClick={() => setMenu(!menu)}>
          <Layers size={17} />
          Layers
        </button>
        {menu && (
          <div>
            {layers.map((l, i) => (
              <button
                key={l}
                aria-pressed={visible[i]}
                onClick={() =>
                  toggle(visible.map((v, j) => (j === i ? !v : v)))
                }
              >
                {l}
                {visible[i] && <Check size={15} />}
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="north">
        N
        <svg width="18" height="21" viewBox="0 0 20 22">
          <path d="M10 1L19 21 10 16 1 21Z" fill="#27394a" />
        </svg>
      </div>
      <div className="zoom">
        {(
          [
            [Plus, "Zoom in", () => setZoom(Math.min(3, zoom * 1.3))],
            [Minus, "Zoom out", () => setZoom(Math.max(0.85, zoom / 1.3))],
            [LocateFixed, "Recenter", home],
          ] as const
        ).map(([Icon, title, fn]) => (
          <button key={title} aria-label={title} onClick={fn}>
            <Icon size={17} />
          </button>
        ))}
      </div>
      <div className="scale">
        <span style={{ width: scale / unit }} />
        {scale} m
      </div>
      <a className="credit" href="https://www.openstreetmap.org/copyright">
        © OpenStreetMap contributors · ODbL
      </a>
    </div>
  );
}
