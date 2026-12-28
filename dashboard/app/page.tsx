"use client";
import { useEffect, useState, useRef } from "react";
import {
  Map,
  Play,
  Plus,
  Landmark,
  FlaskConical,
  CloudSun,
  Clapperboard,
  ChartNoAxesColumn,
  MessagesSquare,
  Settings,
  ChevronRight,
  Pause,
  ArrowUpRight,
  ArrowDownLeft,
  Clock3,
  X,
  RotateCcw,
  Route,
  MapPin,
  LockKeyhole,
} from "lucide-react";
import MapView from "./Map";
import plan from "./map.json";
import Timeline from "./Timeline";
import {
  Arm,
  Summary,
  Pair,
  Delta,
  request,
  done,
  active,
  clock,
  fmt,
  change,
} from "./model";

const destinations = [
  "Explore Barcelona",
  "Continue Simulation",
  "Create Scenario",
  "Urban Planning",
  "Traffic Laboratory",
  "Weather Studio",
  "Cinematic Studio",
  "City Analytics",
  "AI Assistant",
  "Settings",
];
const icons = [
  Map,
  Play,
  Plus,
  Landmark,
  FlaskConical,
  CloudSun,
  Clapperboard,
  ChartNoAxesColumn,
  MessagesSquare,
  Settings,
];
type Dataset = { id: string; body: { network: string } };
const age = (date: string, now: number) => {
  const seconds = Math.max(0, Math.floor((now - Date.parse(date)) / 1000));
  return seconds < 60
    ? seconds + "s ago"
    : seconds < 3600
      ? Math.floor(seconds / 60) + "m ago"
      : seconds < 86400
        ? Math.floor(seconds / 3600) + "h ago"
        : Math.floor(seconds / 86400) + "d ago";
};
export default function Console() {
  const [token, login] = useState(""),
    [draft, password] = useState("");
  const [pairs, list] = useState<Summary[]>([]),
    [datasets, catalog] = useState<Dataset[]>([]);
  const [pair, setPair] = useState<Pair>(),
    [delta, setDelta] = useState<Delta>();
  const [id, choose] = useState(""),
    [index, select] = useState(0),
    [second, seek] = useState(35);
  const [speed, rate] = useState(1),
    [playing, play] = useState(false),
    [arm, inspect] = useState<Arm>("baseline");
  const [modal, open] = useState(-1),
    [reset, center] = useState(0),
    [now, time] = useState(0);
  const [error, fail] = useState(""),
    [status, setStatus] = useState("Loading"),
    [last, updated] = useState(0);
  const [busy, pending] = useState(false),
    [seed, setSeed] = useState(279),
    [dataset, setData] = useState(""),
    [weather, preset] = useState("clear");
  const [retry, refresh] = useState(0),
    [message, tell] = useState("");
  const command = useRef({ body: "", key: "" });
  const dialog = useRef<HTMLDialogElement>(null);
  const lane = plan.lanes[index];
  useEffect(() => {
    time(Date.now());
    const i = setInterval(() => time(Date.now()), 1000);
    return () => clearInterval(i);
  }, []);
  useEffect(() => {
    tell("");
    if (modal >= 0) dialog.current?.showModal();
    else dialog.current?.close();
  }, [modal]);
  useEffect(() => {
    if (!token) return;
    let mounted = true,
      timer: ReturnType<typeof setTimeout>,
      retries = 0;
    const load = async () => {
      try {
        const [all, ds] = await Promise.all([
          request<Summary[]>(token, "pairs"),
          request<Dataset[]>(token, "datasets"),
        ]);
        if (!mounted) return;
        list(all);
        catalog(ds);
        setData((d) => d || ds[0]?.id || "");
        const key = id || all[0]?.id;
        let value: Pair | undefined, comparison: Delta | undefined;
        if (key) {
          value = await request<Pair>(token, "pairs/" + key);
          if (done(value))
            comparison = await request<Delta>(
              token,
              "comparisons/" + value.baseline.id + "/" + value.closure.id,
            );
        }
        if (!mounted) return;
        if (!id && key) choose(key);
        setPair(value);
        setDelta(comparison);
        updated(Date.now());
        fail("");
        retries = 0;
        setStatus(
          !value
            ? "Empty"
            : active(value)
              ? "Processing"
              : done(value)
                ? "Completed"
                : "Incomplete",
        );
        timer = setTimeout(load, value && active(value) ? 1200 : 15000);
      } catch (e) {
        if (!mounted) return;
        const msg = (e as Error).message;
        if (/token|denied/i.test(msg)) {
          logout();
          fail(msg);
          return;
        }
        fail(msg);
        play(false);
        setStatus("Reconnecting");
        timer = setTimeout(load, Math.min(15000, 1500 * 2 ** retries++));
      }
    };
    setStatus("Loading");
    load();
    return () => {
      mounted = false;
      clearTimeout(timer);
    };
  }, [token, id, retry]);
  useEffect(() => {
    if (!playing) return;
    if (second >= 65) {
      play(false);
      return;
    }
    const tick = setTimeout(() => seek(second + 1), 1000 / speed);
    return () => clearTimeout(tick);
  }, [second, playing, speed]);
  function jump(n: number) {
    play(false);
    seek(n);
  }
  function start() {
    if (second === 65) seek(6);
    play(!playing);
  }
  function logout() {
    command.current = { body: "", key: "" };
    login("");
    password("");
    setPair(undefined);
    setDelta(undefined);
    list([]);
    choose("");
    catalog([]);
    setData("");
    fail("");
    play(false);
    open(-1);
    updated(0);
  }
  function navigate(i: number) {
    if (i === 0) {
      center((x) => x + 1);
      select(0);
      open(-1);
    } else if (i === 1 && pair?.[arm].frames.length) {
      if (!playing) start();
      open(-1);
    } else open(i);
  }
  async function launch() {
    const body = { dataset, seed, weather },
      encoded = JSON.stringify(body);
    if (command.current.body !== encoded)
      command.current = { body: encoded, key: crypto.randomUUID() };
    pending(true);
    tell("");
    try {
      const item = await request<Summary>(
        token,
        "pairs",
        body,
        command.current.key,
      );
      command.current.body = "";
      setPair(undefined);
      setDelta(undefined);
      choose(item.id);
      jump(35);
      inspect("baseline");
      open(-1);
    } catch (e) {
      tell((e as Error).message);
    } finally {
      pending(false);
    }
  }
  async function save() {
    pending(true);
    try {
      await request(
        token,
        "views",
        {
          name: "Arago lane " + index,
          east_m: lane.points[1][0],
          north_m: -lane.points[1][1],
          up_m: 120,
          pitch: -90,
          yaw: 0,
          fov: 70,
        },
        crypto.randomUUID(),
      );
      tell("Overhead view saved to the control service.");
    } catch (e) {
      tell((e as Error).message);
    } finally {
      pending(false);
    }
  }
  function exportPair() {
    if (!pair || !delta) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob(
        [
          JSON.stringify(
            {
              schema: "urbanx.pair.v1",
              lane: plan.lanes[0].id,
              source: "Synthetic SUMO",
              ...pair,
              delta,
            },
            null,
            2,
          ),
        ],
        { type: "application/json" },
      ),
    );
    a.download = "urbanx-" + pair.id + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
  if (!token)
    return (
      <main className="login">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            login(draft.trim());
            password("");
            fail("");
          }}
        >
          <strong>
            URBAN<span>X</span>
          </strong>
          <h1>Barcelona operations</h1>
          <p>
            Connect to the local control service with a viewer or operator
            token.
          </p>
          <label>
            Access token
            <input
              required
              minLength={32}
              type="password"
              value={draft}
              onChange={(e) => password(e.target.value)}
              autoComplete="off"
            />
          </label>
          {error && <p role="alert">{error}</p>}
          <button className="primary">
            <LockKeyhole size={17} />
            Connect
          </button>
        </form>
      </main>
    );
  const frame = pair?.[arm].frames[second - 1],
    lost = last > 0 && now - last > 30000;
  const ready = Boolean(
    delta && pair && done(pair) && !lost && !error && status === "Completed",
  );
  const queue = frame?.metrics.queue_m;
  const high = queue != null && queue >= 25;
  const state = lost ? "Stale" : status;
  const current = pair?.[arm].body.result;
  const title = destinations[modal];
  return (
    <main className="shell">
      <header>
        <div className="brand">
          <svg viewBox="0 0 32 32" width="30" height="30" aria-hidden>
            <path
              fill="#1c65d3"
              d="M1 9 15 1 30 9 16 17ZM1 13 14 20 14 31 1 23ZM18 20 31 13 31 23 18 31Z"
            />
          </svg>
          URBAN<span>X</span>
        </div>
        <span className="city">
          Barcelona <ChevronRight size={15} /> Eixample
        </span>
        <span className={"status " + state} role="status">
          <i />
          {state}
        </span>
        <button
          title="Settings"
          aria-label="Settings"
          className="settings"
          onClick={() => open(9)}
        >
          <Settings size={19} />
        </button>
      </header>
      <nav aria-label="Workspaces">
        {icons.slice(0, 9).map((Icon, i) => (
          <button
            key={i}
            title={destinations[i]}
            aria-label={destinations[i]}
            aria-current={i === 4 ? "page" : undefined}
            onClick={() => navigate(i)}
          >
            <Icon size={20} />
          </button>
        ))}
      </nav>
      <div className="work">
        <div className="toolbar">
          <div className="heading">
            <h1>Traffic Laboratory</h1>
            <span>Aragó × Girona</span>
          </div>
          <select
            aria-label="Select comparison"
            value={id || pair?.id || ""}
            onChange={(e) => {
              choose(e.target.value);
              setPair(undefined);
              setDelta(undefined);
              jump(35);
            }}
          >
            {!pairs.length && <option value="">No pairs</option>}
            {pairs.map((p) => (
              <option key={p.id} value={p.id}>
                Pair {p.settings.seed} · {p.id.slice(0, 5)}
              </option>
            ))}
          </select>
          <div className="transport">
            <button
              aria-label={playing ? "Pause playback" : "Play comparison"}
              disabled={!pair?.[arm].frames.length}
              onClick={start}
            >
              {playing ? (
                <Pause size={16} />
              ) : (
                <Play size={16} fill="currentColor" />
              )}
            </button>
            <b>{clock(second)}</b>
            <select
              aria-label="Playback speed"
              value={speed}
              onChange={(e) => rate(+e.target.value)}
            >
              {[0.5, 1, 2, 4].map((n) => (
                <option key={n} value={n}>
                  {n}×
                </option>
              ))}
            </select>
          </div>
          <button className="primary" onClick={() => open(2)}>
            <Plus size={17} />
            New pair
          </button>
        </div>
        {error || lost ? (
          <div className="warning" role="alert">
            {lost ? "Stale data · " : ""}
            {error || "Refresh overdue"}{" "}
            <button onClick={() => refresh((r) => r + 1)}>
              <RotateCcw size={15} />
              Retry
            </button>
          </div>
        ) : null}
        {status === "Incomplete" && pair && (
          <div className="warning" role="alert">
            Baseline {pair.baseline.state} · Closure {pair.closure.state}. Both
            runs must finish to export.
          </div>
        )}
        <div className="middle">
          <MapView
            index={index}
            select={select}
            frame={frame}
            high={high}
            closed={arm === "closure" && !!frame}
            reset={reset}
          />
          <aside>
            <div className="eyebrow">
              <Route size={15} />
              Lane inspector
            </div>
            <h2>Carrer d’Aragó</h2>
            <div className="sub">SUMO · {lane.id}</div>
            <div className="lanes" aria-label="Approach lanes">
              {plan.lanes.map((l, i) => (
                <button
                  key={l.id}
                  aria-pressed={index === i}
                  onClick={() => select(i)}
                >
                  <ArrowDownLeft size={17} />
                  {i}
                </button>
              ))}
            </div>
            <div className="details">
              <span>Length</span>
              <b>{fmt(lane.length, 1)} m</b>
              <span>Model speed limit</span>
              <b>{Math.round(lane.speed * 3.6)} km/h</b>
              <span>Selected state</span>
              <b>{arm === "closure" && index === 0 ? "Restricted" : "Open"}</b>
            </div>
            <hr />
            <div className="row">
              <h3>Approach</h3>
              <small>5 lanes</small>
            </div>
            <div className="switch">
              {armsForUI.map(([key, name]) => (
                <button
                  key={key}
                  aria-pressed={arm === key}
                  onClick={() => inspect(key)}
                >
                  {name}
                </button>
              ))}
            </div>
            <div className="details">
              <span>Queue at {clock(second)}</span>
              <b className={high ? "high" : ""}>
                {high ? "Long · " : ""}
                {fmt(queue, 1)} m
              </b>
              <span>Trip median</span>
              <b>{fmt(current?.median_time_s)} s</b>
              <span>Final arrivals</span>
              <b>
                {current ? current.completed + " / " + current.requested : "—"}
              </b>
            </div>
            <div className="key">
              <span>Moving</span>
              <span>Stopped</span>
            </div>
            <div className="source">
              <Clock3 size={14} />
              Synthetic SUMO · {pair ? age(pair.created, now) : "No run"}
              <br />
              OSM extract · 26 Dec 2026
            </div>
          </aside>
        </div>
        <Timeline
          pair={pair}
          second={second}
          seek={jump}
          exportPair={ready ? exportPair : undefined}
        />
      </div>
      <dialog ref={dialog} onCancel={() => open(-1)} aria-labelledby="panel">
        <div className="row">
          <h2 id="panel">{title}</h2>
          <button aria-label="Close" onClick={() => open(-1)}>
            <X size={18} />
          </button>
        </div>
        {modal === 1 && (
          <p>No recorded frames yet. Start a pair or wait for the worker.</p>
        )}
        {modal === 2 && (
          <>
            <p>
              Run the same 24 synthetic trips twice. The second run closes the
              outer lane after five seconds.
            </p>
            {index !== 0 ? (
              <button onClick={() => select(0)}>
                Select tested lane 0 <ArrowUpRight size={16} />
              </button>
            ) : (
              <>
                <label>
                  Network
                  <select
                    value={dataset}
                    onChange={(e) => setData(e.target.value)}
                  >
                    {datasets.map((d) => (
                      <option key={d.id} value={d.id}>
                        Eixample · {d.body.network.slice(0, 10)} ·{" "}
                        {d.id.slice(0, 5)}
                      </option>
                    ))}
                  </select>
                </label>
                {!datasets.length && (
                  <p>
                    Register the reviewed Eixample network in the control
                    service first.
                  </p>
                )}
                <label>
                  Demand seed
                  <select
                    value={seed}
                    onChange={(e) => setSeed(+e.target.value)}
                  >
                    {[279, 280, 281, 282, 283].map((n) => (
                      <option key={n}>{n}</option>
                    ))}
                  </select>
                </label>
                <label>
                  Weather tag
                  <select
                    value={weather}
                    onChange={(e) => preset(e.target.value)}
                  >
                    <option value="clear">Clear</option>
                    <option value="wet">Wet</option>
                  </select>
                </label>
                <button
                  className="primary"
                  disabled={!dataset || busy || lost || !!error}
                  onClick={launch}
                >
                  <Play size={16} />
                  {busy ? "Submitting…" : "Launch paired run"}
                </button>
              </>
            )}
          </>
        )}
        {modal === 3 && (
          <>
            <p>
              Save an overhead planning view centred on lane {index}. The anchor
              is {lane.points[1][0]} m east and {-lane.points[1][1]} m north of
              the pilot origin.
            </p>
            <button className="primary" disabled={busy} onClick={save}>
              <MapPin size={16} />
              Save view
            </button>
          </>
        )}
        {modal === 4 && (
          <>
            <p>
              Compare baseline and restricted traffic at Aragó × Girona. The
              timeline replays seconds 6–65. A striped road marks an approach
              queue of 25 m or longer. Orange vehicles are stopped.
            </p>
            <button className="primary" onClick={() => open(2)}>
              Create scenario
            </button>
          </>
        )}
        {modal === 5 && (
          <>
            <p>
              Choose a tag for the next pair. Weather does not affect traffic
              physics. Live weather needs a connected observation source.
            </p>
            <div className="switch">
              {["clear", "wet"].map((w) => (
                <button
                  key={w}
                  aria-pressed={weather === w}
                  onClick={() => preset(w)}
                >
                  {w}
                </button>
              ))}
            </div>
            <button onClick={() => open(2)}>Continue to scenario</button>
          </>
        )}
        {modal === 6 && (
          <p>
            Camera cuts require a reviewed Unreal Level Sequence and a running
            UE 5.6 session. Use the desktop pilot for camera work.
          </p>
        )}
        {modal === 7 && (
          <>
            {delta ? (
              <>
                <p>Change from baseline for this matched pair</p>
                <div className="details">
                  <span>Median trip time</span>
                  <b>{change(delta.median_time_s, "s")}</b>
                  <span>95th percentile queue</span>
                  <b>{change(delta.queue_p95_m, "m")}</b>
                </div>
              </>
            ) : (
              <p>Complete a matched pair to compare outcomes.</p>
            )}
          </>
        )}
        {modal === 8 && (
          <p>
            AI queries require an approved inference service and an operator
            command policy. Neither is connected to this console.
          </p>
        )}
        {modal === 9 && (
          <>
            <p>
              The connection token stays in this tab’s memory. Refreshing the
              page signs you out.
            </p>
            <button onClick={logout}>Disconnect</button>
          </>
        )}
        {message && <p role="status">{message}</p>}
      </dialog>
    </main>
  );
}
const armsForUI = [
  ["baseline", "Baseline"],
  ["closure", "Lane closed"],
] as const;
