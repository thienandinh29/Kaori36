import { NextRequest } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";
const allowed =
  /^(learners|topics|topics\/[^/]+|graph|graph\/review|graph\/confirm|placement\/next|attempts|tutor\/hint|uploads|reviews\/due)$/;
// The English pack (specs/web-english): ids are UUIDs, slugs are lowercase with hyphens.
const UUID = "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}";
const SLUG = "[a-z0-9]+(?:-[a-z0-9]+)*";
const allowedEnglish = new RegExp(
  `^(level-tests|level-tests/${UUID}/answers|roadmap|milestones/${SLUG}/tests|` +
    `nodes/${SLUG}/practice|grammar-runs/${UUID}/answers|vocab/session|vocab/levels|vocab/answers|vocab/checks|` +
    `writing/prompts|writing/prompts/check|writing/tests|essays|essays/patterns|essays/${UUID}|essays/${UUID}/corrections|essays/${UUID}/rewrites|` +
    `phrases|phrases/session|phrases/answers|phrases/${UUID}|speech|speech/status|` +
    `lessons|lessons/${SLUG}|lessons/${SLUG}/checkpoints|` +
    `pronunciation/prompts|recordings|recordings/${UUID}|recordings/${UUID}/audio|recordings/${UUID}/labels|reading/review|reading/review/${SLUG}|reading/review/texts/${SLUG}|` +
    `rechecks/next|rechecks/${UUID}/answer|today|today/week|maps|vocab/search|` +
    `reading/texts|reading/texts/${SLUG}|reading/texts/${SLUG}/tests|reading/tests/${UUID}/submit|reading/items/${SLUG}/answer|reading/items/${SLUG}/explanation-flag|` +
    `reading/own-tests|reading/own-tests/summary|reading/own-tests/${UUID}|reading/own-tests/${UUID}/confirm|reading/own-tests/${UUID}/words|` +
    `listening/texts|listening/texts/${SLUG}|listening/passages|listening/passages/${SLUG}|listening/passages/${SLUG}/audio/[0-9]{1,3}|listening/passages/${SLUG}/submit|listening/items/${SLUG}/audio|listening/items/${SLUG}/answer|` +
    `shadowing/texts|shadowing/texts/${SLUG}|vocab/say|vocab/say/status|vocab/say/focus|` +
    `testers/redeem|testers/me|testers/research-consent|speaking/practice|speaking/practice/${UUID}|speaking/tests|speaking/tests/${UUID}|speaking/tests/${UUID}/answers|speaking/tests/${UUID}/finish|speaking/tests/${UUID}/estimate|speaking/tests/${UUID}/pronunciation-trial|speaking/answers/${UUID}/audio|speaking/answers/${UUID}/feedback|speaking/answers/${UUID}/reports|speaking/reports/${UUID}|speaking/trend|speaking/mic-check|` +
    `review/me|review/batches/${UUID}/next|review/batches/${UUID}/items/${SLUG}|` +
    `review/batches/${UUID}/items/${UUID}:[0-9]{1,3}|review/batches/${UUID}/items/${UUID}:[0-9]{1,3}/audio|` +
    `review/batches/${UUID}/items/${UUID}/answers/${UUID}/audio)$`,
);
// The only paths a learner may DELETE: their own essay (specs/writing/step-2.1.md), phrase,
// recording, a Reading test they pasted (specs/listening-reading/step-4.3d.md) and a Speaking
// test they sat (specs/speaking/step-5.4a.md).
const deletable = new RegExp(
  `^(essays|phrases|recordings|reading/own-tests|speaking/tests|speaking/reports)/${UUID}$`,
);
const forwardedParams = [
  "learner_id",
  "subject",
  "course",
  "list",
  "limit",
  "new_limit",
  "max_level",
  "level",
  "topic",
  "prompt_id",
  "consent",
  "take",
  "keep",
  "status",
  "minutes",
  "pace",
  "word",
  "question",
  "q",
];
const learnerCookie = "nodetrail_learner";
// An invited tester's session (specs/speaking/step-5.5.md): kept in an HttpOnly cookie, sent to the API
// in a header on Speaking and tester paths only; the browser's own scripts never read it.
const testerCookie = "nodetrail_tester";
const sessionToken = /^[A-Za-z0-9_-]{43}$/;
const reviewerToken = /^[A-Za-z0-9_-]{43}$/;

async function proxy(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const segments = (await context.params).path;
  if (
    segments.some(
      (segment) => [".", ".."].includes(segment) || /[%/\\?#]/.test(segment),
    )
  )
    return new Response(null, { status: 404 });
  const path = segments.join("/");
  if (!allowed.test(path) && !allowedEnglish.test(path))
    return new Response(null, { status: 404 });
  if (request.method === "DELETE" && !deletable.test(path))
    return new Response(null, { status: 405 });
  if (
    (request.method === "POST" || request.method === "DELETE") &&
    request.headers.get("origin") !== request.nextUrl.origin
  )
    return new Response(null, { status: 403 });
  const origin = process.env.NODETRAIL_API_URL;
  const key = process.env.NODETRAIL_API_KEY;
  const keyHeader = process.env.NODETRAIL_API_KEY_HEADER;
  if (
    process.env.NODETRAIL_DATA_MODE !== "api" ||
    !origin ||
    !key ||
    !keyHeader ||
    !/^[A-Za-z0-9-]+$/.test(keyHeader) ||
    ["host", "content-type", "content-length", "cookie", "origin"].includes(
      keyHeader.toLowerCase(),
    )
  )
    return new Response(null, { status: 503 });
  try {
    const base = new URL(origin);
    if (
      !["http:", "https:"].includes(base.protocol) ||
      base.username ||
      base.password ||
      base.search ||
      base.hash
    )
      return new Response(null, { status: 503 });
    const target = new URL(
      `${base.pathname.replace(/\/$/, "")}/${path}`,
      base.origin,
    );
    for (const name of forwardedParams) {
      const value = request.nextUrl.searchParams.get(name);
      if (value) target.searchParams.set(name, value);
    }
    const headers = new Headers({ [keyHeader]: key });
    const token = request.cookies.get(learnerCookie)?.value;
    if (token && sessionToken.test(token))
      headers.set("Cookie", `${learnerCookie}=${token}`);
    const tester = request.cookies.get(testerCookie)?.value;
    if (
      tester &&
      sessionToken.test(tester) &&
      (path.startsWith("speaking/") || path.startsWith("testers/"))
    )
      headers.set("X-Tester-Session", tester);
    const contentType = request.headers.get("content-type");
    if (contentType) headers.set("content-type", contentType);
    if (
      path === "uploads" &&
      request.headers.get("x-demo-upload-consent") === "demo-v1"
    )
      headers.set("X-Demo-Upload-Consent", "demo-v1");
    // The reviewer portal's private token (specs/validation/step-v2.md): only on its own paths.
    const reviewer = request.headers.get("x-reviewer-token");
    if (path.startsWith("review/") && reviewer && reviewerToken.test(reviewer))
      headers.set("X-Reviewer-Token", reviewer);
    const signals = AbortSignal.any([
      request.signal,
      AbortSignal.timeout(25000),
    ]);
    let body: Uint8Array | undefined;
    if (request.method === "POST") {
      const limit =
        path === "uploads"
          ? Number(process.env.NODETRAIL_MAX_UPLOAD_BYTES) + 64 * 1024
          : path === "recordings" ||
              path === "vocab/say" ||
              path === "speaking/mic-check"
            ? 600 * 1024 // a 15-second 16 kHz mono WAV is about 480 KB
            : /^speaking\/tests\/[^/]+\/answers$/.test(path)
              ? 4300 * 1024 // a two-minute answer and its grace: about 4.2 MB
              : 64 * 1024;
      if (
        !Number.isSafeInteger(limit) ||
        (limit <= 64 * 1024 && path === "uploads")
      )
        return new Response(null, { status: 503 });
      const reader = request.body?.getReader();
      const chunks: Uint8Array[] = [];
      let size = 0;
      if (reader) {
        while (true) {
          const next = await reader.read();
          if (next.done) break;
          size += next.value.byteLength;
          if (size > limit) {
            await reader.cancel();
            return new Response(null, { status: 413 });
          }
          chunks.push(next.value);
        }
      }
      body = new Uint8Array(size);
      let offset = 0;
      for (const chunk of chunks) {
        body.set(chunk, offset);
        offset += chunk.byteLength;
      }
    }
    const response = await fetch(target, {
      method: request.method,
      headers,
      body: body as BodyInit | undefined,
      cache: "no-store",
      signal: signals,
      redirect: "error",
    });
    const responseHeaders = new Headers({
      "Content-Type":
        response.headers.get("content-type") ?? "application/json",
      "Cache-Control": "no-store",
    });
    // Scope the backend credential to this origin; never forward arbitrary cookies.
    if (path === "learners" && response.ok && request.method === "POST") {
      const issued = response.headers
        .get("set-cookie")
        ?.match(/(?:^|,\s*)nodetrail_learner=([A-Za-z0-9_-]{43})(?:;|$)/)?.[1];
      if (issued)
        responseHeaders.set(
          "Set-Cookie",
          `${learnerCookie}=${issued}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax${request.nextUrl.protocol === "https:" ? "; Secure" : ""}`,
        );
    }
    // Redeeming an invite: the session goes into a cookie and is taken out of the body.
    if (path === "testers/redeem" && response.ok && request.method === "POST") {
      const body = (await response.json()) as { session?: unknown } & Record<
        string,
        unknown
      >;
      const { session, ...rest } = body;
      if (typeof session !== "string" || !sessionToken.test(session))
        return new Response(null, { status: 502 });
      responseHeaders.set(
        "Set-Cookie",
        `${testerCookie}=${session}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax${request.nextUrl.protocol === "https:" ? "; Secure" : ""}`,
      );
      return new Response(JSON.stringify(rest), {
        status: response.status,
        headers: responseHeaders,
      });
    }
    return new Response(response.status === 204 ? null : response.body, {
      status: response.status,
      headers: responseHeaders,
    });
  } catch {
    return new Response(null, { status: 502 });
  }
}
export { proxy as DELETE, proxy as GET, proxy as POST };
