/**
 * Local development server for Carnet de Recettes de Myriam (PWA + Vercel API routes).
 * Usage:
 *   $env:EDIT_PIN="1234"; $env:ALLOW_LOCAL_FS="1"; node scripts/dev_server.mjs
 */
import http from "node:http";
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

import stateHandler from "../api/state.js";
import chatHandler from "../api/chat.js";
import mcpHandler from "../api/mcp.js";
import liveTokenHandler from "../api/live-token.js";
import shareTargetHandler from "../api/share-target.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(__dirname);
const DOCS_DIR = path.join(ROOT, "docs");
const PORT = Number(process.env.PORT || 3456);

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".webmanifest": "application/manifest+json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".css": "text/css; charset=utf-8",
};

function wrapRes(res) {
  res.status = (code) => {
    res.statusCode = code;
    return res;
  };
  res.json = (obj) => {
    if (!res.headersSent) {
      res.setHeader("Content-Type", "application/json; charset=utf-8");
    }
    res.end(JSON.stringify(obj));
    return res;
  };
  return res;
}

async function readBody(req) {
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  const raw = Buffer.concat(chunks).toString("utf8");
  if (!raw) return {};
  try {
    return JSON.parse(raw);
  } catch {
    return raw;
  }
}

const server = http.createServer(async (req, res) => {
  wrapRes(res);
  const url = new URL(req.url, `http://${req.headers.host || "localhost"}`);
  req.query = Object.fromEntries(url.searchParams.entries());

  if (url.pathname === "/api/state") {
    return stateHandler(req, res);
  }
  if (url.pathname === "/api/chat") {
    req.body = await readBody(req);
    return chatHandler(req, res);
  }
  if (url.pathname === "/api/mcp") {
    req.body = await readBody(req);
    return mcpHandler(req, res);
  }
  if (url.pathname === "/api/live-token") {
    req.body = await readBody(req);
    return liveTokenHandler(req, res);
  }
  if (url.pathname === "/share-target" || url.pathname === "/api/share-target") {
    return shareTargetHandler(req, res);
  }

  let relPath = decodeURIComponent(url.pathname);
  if (relPath === "/") relPath = "/index.html";
  const filePath = path.resolve(DOCS_DIR, "." + relPath);
  if (!filePath.startsWith(DOCS_DIR)) {
    return res.status(403).end("Forbidden");
  }

  try {
    const data = await fs.readFile(filePath);
    const ext = path.extname(filePath).toLowerCase();
    res.setHeader("Content-Type", MIME[ext] || "application/octet-stream");
    res.statusCode = 200;
    res.end(data);
  } catch {
    res.statusCode = 404;
    res.end("Not Found");
  }
});

server.listen(PORT, "127.0.0.1", () => {
  console.log(`Carnet de Recettes PWA ready on http://127.0.0.1:${PORT}`);
});
