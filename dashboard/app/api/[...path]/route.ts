const uuid = "[a-f0-9-]{36}";
const allowed = new RegExp(
  "^(datasets|views|pairs(?:/" +
    uuid +
    ")?|comparisons/" +
    uuid +
    "/" +
    uuid +
    ")$",
);
async function bridge(
  req: Request,
  ctx: { params: Promise<{ path: string[] }> },
) {
  const path = (await ctx.params).path.join("/");
  const auth = req.headers.get("authorization") || "";
  if (!allowed.test(path) || !/^Bearer [!-~]{32,256}$/.test(auth))
    return new Response(null, { status: 403 });
  const headers = new Headers({ Authorization: auth });
  let body;
  if (req.method === "POST") {
    const key = req.headers.get("idempotency-key");
    if (!key || !["pairs", "views"].includes(path))
      return new Response(null, { status: 400 });
    body = await req.text();
    if (body.length > 1024) return new Response(null, { status: 413 });
    headers.set("Content-Type", "application/json");
    headers.set("Idempotency-Key", key);
  }
  try {
    const upstream = await fetch(
      (process.env.URBANX_API || "http://127.0.0.1:8021") + "/v1/" + path,
      {
        method: req.method,
        headers,
        body,
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.timeout(7000),
      },
    );
    return new Response(upstream.body, {
      status: upstream.status,
      headers: {
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
      },
    });
  } catch {
    return Response.json(
      { detail: "Control service unreachable" },
      { status: 503 },
    );
  }
}
export { bridge as GET, bridge as POST };
