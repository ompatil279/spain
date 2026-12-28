export type Arm = "baseline" | "closure";
export type Actor = {
  east_m: number;
  north_m: number;
  speed_mps: number;
  yaw: number;
};
export type Frame = {
  tick: number;
  actors: Record<string, Actor>;
  metrics: { queue_m: number | null; completed: number };
};
export type Run = {
  id: string;
  state: string;
  frames: Frame[];
  body: {
    network: string;
    result: null | {
      completed: number;
      requested: number;
      median_time_s: number | null;
      queue_p95_m: number;
      input: string;
    };
  };
};
type Settings = { dataset: string; seed: number; weather: string };
export type Summary = { id: string; settings: Settings; created: string };
export type Pair = Summary & Record<Arm, Run>;
export type Delta = { median_time_s: number | null; queue_p95_m: number };
export const arms: Arm[] = ["baseline", "closure"];
export const fmt = (value?: number | null, precision = 2) =>
  value == null ? "—" : value.toFixed(precision);
export const change = (n: number | null, unit: string) =>
  n == null ? "—" : (n > 0 ? "+" : "") + fmt(n) + " " + unit;
export const clock = (s: number) =>
  [Math.floor(s / 60), s % 60].map((n) => String(n).padStart(2, "0")).join(":");
export const done = (p: Pair) => arms.every((a) => p[a].state === "completed");
export const active = (p: Pair) =>
  arms.some((a) => ["queued", "running"].includes(p[a].state));
export async function request<T>(
  token: string,
  path: string,
  body?: object,
  key?: string,
): Promise<T> {
  const res = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    cache: "no-store",
    signal: AbortSignal.timeout(9000),
    headers: {
      Authorization: "Bearer " + token,
      ...(key
        ? { "Idempotency-Key": key, "Content-Type": "application/json" }
        : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok)
    throw Error(
      (
        {
          401: "Access denied",
          403: "Check your token or operator permissions",
          409: "Revision conflict or unmatched runs",
          429: "Queue full. Two slots required.",
        } as Record<number, string>
      )[res.status] || "Control service unavailable",
    );
  return res.json();
}
