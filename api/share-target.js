export const config = {
  api: {
    bodyParser: false,
  },
};

const MAX_FALLBACK_BODY_BYTES = 2_000_000;
const MAX_REDIRECT_TEXT_CHARS = 3_800;

async function readRawBuffer(req) {
  if (Buffer.isBuffer(req.body)) return req.body;
  if (typeof req.body === "string") return Buffer.from(req.body, "utf8");
  const chunks = [];
  let total = 0;
  for await (const chunk of req) {
    const buf = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
    if (total + buf.byteLength > MAX_FALLBACK_BODY_BYTES) break;
    chunks.push(buf);
    total += buf.byteLength;
  }
  return Buffer.concat(chunks);
}

/**
 * Cold-install safety net for PWA Web Share Target (`POST /share-target`).
 * Normally intercepted locally by `docs/sw.js` (0 network cost, unlimited text + images).
 * If Android invokes `/share-target` right after install before the Service Worker activates,
 * this endpoint parses the form fields and redirects 303 to `/` so the share still succeeds.
 */
export default async function handler(req, res) {
  if (req.method !== "POST") {
    res.statusCode = 302;
    res.setHeader("Location", "/");
    return res.end();
  }

  try {
    const rawBuf = await readRawBuffer(req);
    const contentType = req.headers["content-type"] || "application/x-www-form-urlencoded";
    const webReq = new Request("http://localhost/share-target", {
      method: "POST",
      headers: { "content-type": contentType },
      body: rawBuf,
    });
    const formData = await webReq.formData();

    const title = String(formData.get("share_title") || "").trim().slice(0, 300);
    const text = String(formData.get("share_text") || "").trim().slice(0, MAX_REDIRECT_TEXT_CHARS);
    const url = String(formData.get("share_url") || "").trim().slice(0, 1_500);

    const params = new URLSearchParams();
    if (title) params.set("share_title", title);
    if (text) params.set("share_text", text);
    if (url) params.set("share_url", url);

    const qs = params.toString();
    res.statusCode = 303;
    res.setHeader("Cache-Control", "no-store, max-age=0");
    res.setHeader("Location", qs ? `/?${qs}` : "/");
    return res.end();
  } catch {
    res.statusCode = 303;
    res.setHeader("Location", "/");
    return res.end();
  }
}
