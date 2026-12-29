import dns from "node:dns/promises";
import net from "node:net";

const BROWSER_UA =
  "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36";

const MAX_HTML_BYTES = 1_800_000; // 1.8 MB HTML
const MAX_IMAGE_BYTES = 8_000_000; // 8 MB image for Gemini Vision
const MAX_STORABLE_IMAGE_BYTES = 850_000; // <= 850 KB eligible for Git storage in docs/images/
const MAX_PDF_BYTES = 10_000_000; // 10 MB PDF
const MAX_INLINE_VIDEO_BYTES = 12_000_000; // <= 12 MB sent via inline_data
const MAX_FILE_API_VIDEO_BYTES = 38_000_000; // <= 38 MB uploaded via Gemini Files API
const FETCH_TIMEOUT_MS = 14_000;

/**
 * Check if an IPv4 or IPv6 address is private, loopback, link-local, or reserved (SSRF protection).
 */
export function isPrivateIp(ip) {
  if (!ip) return true;
  const normalized = ip.toLowerCase().trim();

  if (normalized === "::1" || normalized === "::" || normalized === "0.0.0.0") {
    return true;
  }

  if (net.isIPv4(normalized)) {
    const parts = normalized.split(".").map(Number);
    const [a, b] = parts;
    if (a === 0 || a === 10 || a === 127) return true;
    if (a === 169 && b === 254) return true; // link-local / cloud metadata
    if (a === 172 && b >= 16 && b <= 31) return true;
    if (a === 192 && b === 168) return true;
    if (a === 100 && b >= 64 && b <= 127) return true; // CGNAT
    if (a >= 224) return true; // multicast & reserved
    return false;
  }

  if (net.isIPv6(normalized)) {
    // Seul 2000::/3 est public. Tout le reste (boucle locale, ULA, IPv4 encapsulée quelle que soit
    // son écriture) est refusé, ainsi que Teredo (2001:0::/32) et 6to4 (2002::/16) qui cachent une IPv4.
    return !/^[23][0-9a-f]{3}:/.test(normalized) || /^(2002:|2001:(0{1,4}:|:))/.test(normalized);
  }

  return true;
}

/**
 * Validate a public HTTP/HTTPS URL and guard against SSRF.
 */
export async function assertSafePublicUrl(rawUrl, { skipDns = false } = {}) {
  let parsed;
  try {
    parsed = new URL(String(rawUrl || "").trim());
  } catch {
    throw new Error("Ce lien ne semble pas valide (il doit commencer par http:// ou https://).");
  }

  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    throw new Error("Seuls les liens web http:// ou https:// sont acceptés.");
  }

  const host = parsed.hostname.toLowerCase().replace(/^\[|\]$/g, "");
  if (
    !host ||
    host === "localhost" ||
    host.endsWith(".localhost") ||
    host.endsWith(".local") ||
    host.endsWith(".internal") ||
    host.endsWith(".home") ||
    host.endsWith(".lan")
  ) {
    throw new Error("Ce lien pointe vers une adresse locale non autorisée.");
  }

  if (net.isIP(host)) {
    if (isPrivateIp(host)) {
      throw new Error("Ce lien pointe vers une adresse réseau privée non autorisée.");
    }
    return parsed;
  }

  if (!host.includes(".")) {
    throw new Error("Le nom du site dans ce lien est incomplet.");
  }

  if (!skipDns) {
    let records;
    try {
      records = await dns.lookup(host, { all: true });
    } catch {
      throw new Error(`Impossible de joindre le site « ${host} ». Vérifie que le lien est complet.`);
    }
    if (!records || records.length === 0 || records.some((r) => isPrivateIp(r.address))) {
      throw new Error("Adresse réseau non autorisée.");
    }
  }

  return parsed;
}

/**
 * Fetch a public URL following up to 5 validated redirects, with size cap and timeout.
 */
async function safeFetchBuffer(rawUrl, { maxBytes = MAX_HTML_BYTES, accept = "*/*", headers = {} } = {}) {
  let currentUrl = String(rawUrl).trim();

  for (let hop = 0; hop <= 5; hop++) {
    const parsed = await assertSafePublicUrl(currentUrl);
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);

    let res;
    try {
      res = await fetch(parsed.toString(), {
        method: "GET",
        redirect: "manual",
        signal: controller.signal,
        headers: {
          "User-Agent": BROWSER_UA,
          Accept: accept,
          "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
          ...headers,
        },
      });
    } finally {
      clearTimeout(timer);
    }

    if ([301, 302, 303, 307, 308].includes(res.status)) {
      const loc = res.headers.get("location");
      if (!loc) throw new Error("Redirection invalide sur ce lien.");
      currentUrl = new URL(loc, parsed).toString();
      continue;
    }

    if (!res.ok) {
      const err = new Error(`HTTP ${res.status}`);
      err.httpStatus = res.status;
      err.finalUrl = parsed.toString();
      throw err;
    }

    const contentType = (res.headers.get("content-type") || "").toLowerCase();
    const contentLength = Number(res.headers.get("content-length") || 0);
    if (contentLength && contentLength > maxBytes) {
      const err = new Error(`Fichier trop volumineux (${Math.round(contentLength / 1024 / 1024)} Mo).`);
      err.tooLarge = true;
      throw err;
    }

    const reader = res.body?.getReader();
    if (!reader) {
      const ab = await res.arrayBuffer();
      return {
        buffer: Buffer.from(ab.slice(0, maxBytes)),
        truncated: ab.byteLength > maxBytes,
        contentType,
        finalUrl: parsed.toString(),
      };
    }

    const chunks = [];
    let total = 0;
    let truncated = false;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      if (total + value.byteLength > maxBytes) {
        const remaining = maxBytes - total;
        if (remaining > 0) chunks.push(Buffer.from(value.subarray(0, remaining)));
        total = maxBytes;
        truncated = true;
        try {
          await reader.cancel();
        } catch {
          // ignore
        }
        break;
      }
      chunks.push(Buffer.from(value));
      total += value.byteLength;
    }

    return {
      buffer: Buffer.concat(chunks),
      truncated,
      contentType,
      finalUrl: parsed.toString(),
    };
  }

  throw new Error("Trop de redirections successives sur ce lien.");
}

/* ---------------- HTML & Schema.org Helpers ---------------- */

function decodeHtmlEntities(str) {
  if (!str) return "";
  return String(str)
    .replace(/&nbsp;/gi, " ")
    .replace(/&amp;/gi, "&")
    .replace(/&quot;/gi, '"')
    .replace(/&#39;|&apos;/gi, "'")
    .replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">")
    .replace(/&rsquo;|&lsquo;/gi, "’")
    .replace(/&ldquo;|&rdquo;|&laquo;|&raquo;/gi, '"')
    .replace(/&ndash;|&mdash;/gi, "–")
    .replace(/&deg;/gi, "°")
    .replace(/&oelig;/gi, "œ")
    .replace(/&OElig;/gi, "Œ")
    .replace(/&frac12;/gi, "1/2")
    .replace(/&frac14;/gi, "1/4")
    .replace(/&frac34;/gi, "3/4")
    .replace(/&#x([0-9a-f]+);/gi, (_, hex) => {
      try {
        return String.fromCodePoint(parseInt(hex, 16));
      } catch {
        return _;
      }
    })
    .replace(/&#(\d+);/g, (_, dec) => {
      try {
        return String.fromCodePoint(parseInt(dec, 10));
      } catch {
        return _;
      }
    });
}

export function formatIsoDurationFr(iso) {
  if (!iso || typeof iso !== "string") return "";
  const m = /^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$/i.exec(iso.trim());
  if (!m) return iso.trim();
  const days = Number(m[1] || 0);
  const hours = Number(m[2] || 0);
  const mins = Number(m[3] || 0);
  const secs = Number(m[4] || 0);
  const parts = [];
  if (days) parts.push(`${days} j`);
  if (hours) parts.push(`${hours} h`);
  if (mins) parts.push(hours ? String(mins).padStart(2, "0") : `${mins} min`);
  if (!days && !hours && !mins && secs) parts.push(`${secs} s`);
  return parts.join(" ").trim();
}

function extractMetaTags(html) {
  const meta = {};
  const titleMatch = /<title[^>]*>([\s\S]*?)<\/title>/i.exec(html);
  if (titleMatch) {
    meta.title = decodeHtmlEntities(titleMatch[1].replace(/\s+/g, " ").trim());
  }

  const tagRegex = /<meta\s+[^>]*>/gi;
  let match;
  while ((match = tagRegex.exec(html)) !== null) {
    const tag = match[0];
    const keyMatch = /(?:property|name|itemprop)\s*=\s*["']([^"']+)["']/i.exec(tag);
    const valMatch = /content\s*=\s*["']([^"']*)["']/i.exec(tag);
    if (keyMatch && valMatch) {
      const key = keyMatch[1].toLowerCase().trim();
      const val = decodeHtmlEntities(valMatch[1].trim());
      if (val && !meta[key]) {
        meta[key] = val;
      }
    }
  }
  return meta;
}

function findRecipeNodesInJsonLd(node, found = []) {
  if (!node) return found;
  if (Array.isArray(node)) {
    for (const item of node) findRecipeNodesInJsonLd(item, found);
    return found;
  }
  if (typeof node === "object") {
    const rawType = node["@type"];
    const types = Array.isArray(rawType) ? rawType : rawType ? [rawType] : [];
    if (types.some((t) => String(t).toLowerCase().endsWith("recipe"))) {
      found.push(node);
    }
    if (node["@graph"]) findRecipeNodesInJsonLd(node["@graph"], found);
    if (node.mainEntity) findRecipeNodesInJsonLd(node.mainEntity, found);
    if (node.itemListElement) findRecipeNodesInJsonLd(node.itemListElement, found);
  }
  return found;
}

function flattenInstructions(inst) {
  if (!inst) return [];
  if (typeof inst === "string") {
    return inst
      .split(/\r?\n+/)
      .map((s) => decodeHtmlEntities(s.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim()))
      .filter(Boolean);
  }
  if (Array.isArray(inst)) {
    return inst.flatMap((item) => flattenInstructions(item));
  }
  if (typeof inst === "object") {
    const out = [];
    if (inst.name && inst.itemListElement) {
      out.push(`(${decodeHtmlEntities(String(inst.name).trim())})`);
    }
    if (inst.text) {
      out.push(
        decodeHtmlEntities(
          String(inst.text)
            .replace(/<[^>]+>/g, " ")
            .replace(/\s+/g, " ")
            .trim()
        )
      );
    }
    if (inst.itemListElement) {
      out.push(...flattenInstructions(inst.itemListElement));
    }
    return out.filter(Boolean);
  }
  return [];
}

function resolveImageUrlFromSchema(imgField, baseUrl) {
  if (!imgField) return null;
  let candidate = null;
  if (typeof imgField === "string") candidate = imgField;
  else if (Array.isArray(imgField)) return resolveImageUrlFromSchema(imgField[0], baseUrl);
  else if (typeof imgField === "object") candidate = imgField.url || imgField.contentUrl || null;
  if (!candidate) return null;
  try {
    return new URL(candidate, baseUrl).toString();
  } catch {
    return null;
  }
}

export function parseHtmlRecipeSignals(html, baseUrl) {
  const meta = extractMetaTags(html);

  // Parse all JSON-LD blocks
  const jsonLdRecipes = [];
  const ldRegex = /<script[^>]+type\s*=\s*["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi;
  let ldMatch;
  while ((ldMatch = ldRegex.exec(html)) !== null) {
    const raw = ldMatch[1].trim();
    if (!raw) continue;
    try {
      const cleaned = raw.replace(/^\s*<!--|-->\s*$/g, "");
      const parsed = JSON.parse(cleaned);
      findRecipeNodesInJsonLd(parsed, jsonLdRecipes);
    } catch {
      // Ignore malformed JSON-LD blocks
    }
  }

  let structuredRecipe = null;
  if (jsonLdRecipes.length > 0) {
    const r = jsonLdRecipes[0];
    const yieldVal = Array.isArray(r.recipeYield) ? r.recipeYield[0] : r.recipeYield;
    const catVal = Array.isArray(r.recipeCategory) ? r.recipeCategory.join(", ") : r.recipeCategory;
    const kwVal = Array.isArray(r.keywords) ? r.keywords.join(", ") : r.keywords;

    structuredRecipe = {
      name: decodeHtmlEntities(r.name || ""),
      description: decodeHtmlEntities(r.description || ""),
      servings: yieldVal ? decodeHtmlEntities(String(yieldVal)) : "",
      prep_time: formatIsoDurationFr(r.prepTime) || "",
      cook_time: formatIsoDurationFr(r.cookTime) || "",
      total_time: formatIsoDurationFr(r.totalTime) || "",
      category_hint: catVal ? decodeHtmlEntities(String(catVal)) : "",
      keywords: kwVal ? decodeHtmlEntities(String(kwVal)) : "",
      ingredients: Array.isArray(r.recipeIngredient)
        ? r.recipeIngredient
            .map((i) => decodeHtmlEntities(String(i).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim()))
            .filter(Boolean)
        : [],
      steps: flattenInstructions(r.recipeInstructions),
      image_url: resolveImageUrlFromSchema(r.image, baseUrl),
    };
  }

  // Strip noise tags to produce clean readable text
  const readableText = decodeHtmlEntities(
    html
      .replace(/<!--[\s\S]*?-->/g, " ")
      .replace(/<(script|style|svg|noscript|iframe|nav|footer)[^>]*>[\s\S]*?<\/\1>/gi, " ")
      .replace(/<\/(p|div|li|h[1-6]|tr|section|article|br)>/gi, "\n")
      .replace(/<br\s*\/?>/gi, "\n")
      .replace(/<li[^>]*>/gi, "\n- ")
      .replace(/<[^>]+>/g, " ")
      .replace(/[ \t]+/g, " ")
      .replace(/\n{3,}/g, "\n\n")
      .trim()
  ).slice(0, 24_000);

  const ogImage = meta["og:image:secure_url"] || meta["og:image"] || meta["twitter:image"] || null;
  const ogVideo =
    meta["og:video:secure_url"] || meta["og:video:url"] || meta["og:video"] || meta["twitter:player:stream"] || null;

  let leadImageUrl = structuredRecipe?.image_url || ogImage || null;
  if (leadImageUrl) {
    try {
      leadImageUrl = new URL(leadImageUrl, baseUrl).toString();
    } catch {
      leadImageUrl = null;
    }
  }

  let leadVideoUrl = ogVideo || null;
  if (leadVideoUrl) {
    try {
      leadVideoUrl = new URL(leadVideoUrl, baseUrl).toString();
    } catch {
      leadVideoUrl = null;
    }
  }

  return {
    meta,
    structuredRecipe,
    readableText,
    leadImageUrl,
    leadVideoUrl,
  };
}

/* ---------------- Platform Detectors (YouTube, TikTok, Instagram) ---------------- */

export function parseYouTubeVideoId(rawUrl) {
  try {
    const u = new URL(rawUrl);
    const host = u.hostname.toLowerCase().replace(/^www\.|^m\./, "");
    if (host === "youtu.be") {
      const id = u.pathname.split("/").filter(Boolean)[0];
      return id && /^[\w-]{11}$/.test(id) ? id : null;
    }
    if (host === "youtube.com" || host === "youtube-nocookie.com") {
      if (u.pathname === "/watch") {
        const id = u.searchParams.get("v");
        return id && /^[\w-]{11}$/.test(id) ? id : null;
      }
      const m = /^\/(?:shorts|embed|live|v)\/([\w-]{11})/.exec(u.pathname);
      if (m) return m[1];
    }
  } catch {
    // ignore
  }
  return null;
}

function isTikTokUrl(rawUrl) {
  try {
    const host = new URL(rawUrl).hostname.toLowerCase();
    return host === "tiktok.com" || host.endsWith(".tiktok.com");
  } catch {
    return false;
  }
}

function parseInstagramShortcode(rawUrl) {
  try {
    const u = new URL(rawUrl);
    const host = u.hostname.toLowerCase().replace(/^www\./, "");
    if (host !== "instagram.com") return null;
    const m = /^\/(p|reel|reels|tv)\/([A-Za-z0-9_-]+)/.exec(u.pathname);
    return m ? { kind: m[1], code: m[2] } : null;
  } catch {
    return null;
  }
}

/**
 * Detect public Gemini shared conversation URLs (`gemini.google.com/share/<id>` or `g.co/gemini/share/<id>`)
 * as well as private non-shared Gemini chat URLs (`gemini.google.com/app/...` or `/gem/...`).
 */
export function parseGeminiUrlInfo(rawUrl) {
  try {
    const u = new URL(rawUrl);
    const host = u.hostname.toLowerCase().replace(/^www\./, "");
    if (host === "g.co") {
      const m = /^\/gemini\/share\/([A-Za-z0-9_-]{8,64})(?:\/|$)/.exec(u.pathname);
      if (m) {
        return {
          kind: "share",
          shareId: m[1],
          canonicalUrl: `https://gemini.google.com/share/${m[1]}`,
        };
      }
    }
    if (host === "gemini.google.com" || host === "bard.google.com") {
      const shareMatch = /^\/(?:u\/\d+\/)?share\/([A-Za-z0-9_-]{8,64})(?:\/|$)/.exec(u.pathname);
      if (shareMatch) {
        return {
          kind: "share",
          shareId: shareMatch[1],
          canonicalUrl: `https://gemini.google.com/share/${shareMatch[1]}`,
        };
      }
      if (/^\/(?:u\/\d+\/)?(?:app|gem|gems)(?:\/|$)/.test(u.pathname)) {
        return {
          kind: "private_app",
          shareId: null,
          canonicalUrl: u.toString(),
        };
      }
    }
  } catch {
    // ignore invalid URL
  }
  return null;
}

/**
 * Parse Google's `batchexecute` (`rpcids=ujx1Bf`) payload for a shared Gemini conversation
 * into a clean chronological transcript (user requests, Gemini answers, and any Canvas document).
 */
export function parseGeminiShareRpcPayload(rpcBody) {
  const cleaned = String(rpcBody || "").replace(/^\)\]\}'\s*/, "");
  let inner = null;

  for (const line of cleaned.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed.startsWith("[")) continue;
    try {
      const parsed = JSON.parse(trimmed);
      if (!Array.isArray(parsed)) continue;
      const entry = parsed.find((x) => Array.isArray(x) && x[0] === "wrb.fr" && x[1] === "ujx1Bf");
      if (!entry) continue;
      if (typeof entry[2] === "string") {
        inner = JSON.parse(entry[2]);
        break;
      }
      if (entry[2] == null && Array.isArray(entry[5])) {
        return { notFound: true, title: "", turnCount: 0, transcript: "" };
      }
    } catch {
      // ignore non-JSON chunk length lines
    }
  }

  if (!inner || !Array.isArray(inner[0])) return null;
  const root = inner[0];
  const rawTurns = Array.isArray(root[1]) ? root[1] : [];
  const title = typeof root[2]?.[1] === "string" ? root[2][1].trim() : "";

  const formattedTurns = [];
  rawTurns.forEach((turn, idx) => {
    if (!Array.isArray(turn)) return;
    const userParts = Array.isArray(turn[2]?.[0])
      ? turn[2][0].filter((x) => typeof x === "string" && x.trim())
      : [];
    const userText = userParts.join("\n").trim();

    const candidates = Array.isArray(turn[3]?.[0]) ? turn[3][0] : [];
    const chosenId = typeof turn[1]?.[2] === "string" ? turn[1][2] : null;
    const cand =
      (chosenId && candidates.find((c) => Array.isArray(c) && c[0] === chosenId)) ||
      candidates[0] ||
      null;

    let modelText = "";
    if (Array.isArray(cand)) {
      const textParts = Array.isArray(cand[1])
        ? cand[1].filter((x) => typeof x === "string" && x.trim())
        : [];
      modelText = textParts.join("\n").trim();

      // Extract Gemini Canvas / Immersive artifact document if present
      const canvasDocs = Array.isArray(cand[30]) ? cand[30] : [];
      for (const doc of canvasDocs) {
        const docBody =
          (typeof doc?.[4] === "string" && doc[4].trim()) ||
          (typeof doc?.[14]?.[0] === "string" && doc[14][0].trim()) ||
          "";
        if (!docBody) continue;
        if (/^(?:```html\s*)?<!doctype|<html/i.test(docBody)) {
          const stripped = decodeHtmlEntities(
            docBody
              .replace(/^```html\s*|```$/gi, "")
              .replace(/<(script|style|svg|noscript)[^>]*>[\s\S]*?<\/\1>/gi, " ")
              .replace(/<\/(p|div|li|h[1-6]|tr|section|article|br)>/gi, "\n")
              .replace(/<[^>]+>/g, " ")
              .replace(/[ \t]+/g, " ")
              .replace(/\n{3,}/g, "\n\n")
              .trim()
          );
          if (stripped) modelText += `\n\n[Fiche Gemini Canvas]\n${stripped.slice(0, 14_000)}`;
        } else {
          modelText += `\n\n[Fiche Gemini Canvas]\n${docBody.slice(0, 18_000)}`;
        }
      }
    }

    if (userText || modelText) {
      formattedTurns.push(
        `--- Échange ${idx + 1} ---\n` +
          (userText ? `Demande de Myriam :\n${userText}\n\n` : "") +
          (modelText ? `Réponse de Gemini :\n${modelText}` : "")
      );
    }
  });

  if (formattedTurns.length === 0) return null;

  // Keep recent turns intact if the discussion is very long (the final retained recipe is at the end)
  let transcript = formattedTurns.join("\n\n");
  const MAX_TRANSCRIPT_CHARS = 36_000;
  if (transcript.length > MAX_TRANSCRIPT_CHARS) {
    const head = formattedTurns[0].slice(0, 4_000);
    const tail = transcript.slice(-(MAX_TRANSCRIPT_CHARS - head.length - 120));
    transcript = `${head}\n\n[... échanges intermédiaires abrégés ...]\n\n${tail}`;
  }

  return {
    notFound: false,
    title,
    turnCount: formattedTurns.length,
    transcript,
  };
}

async function fetchGeminiSharedConversation(shareId) {
  const freq = JSON.stringify([[["ujx1Bf", JSON.stringify([null, shareId, [4]]), null, "generic"]]]);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);
  try {
    const res = await fetch(
      `https://gemini.google.com/_/BardChatUi/data/batchexecute?rpcids=ujx1Bf&source-path=${encodeURIComponent(
        `/share/${shareId}`
      )}&hl=fr&rt=c`,
      {
        method: "POST",
        signal: controller.signal,
        headers: {
          "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
          "User-Agent": BROWSER_UA,
          "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
        },
        body: `f.req=${encodeURIComponent(freq)}&`,
      }
    );
    if (!res.ok) return null;
    const text = await res.text();
    return parseGeminiShareRpcPayload(text);
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

async function fetchOptionalImage(imageUrl) {
  if (!imageUrl) return null;
  try {
    const img = await safeFetchBuffer(imageUrl, {
      maxBytes: MAX_IMAGE_BYTES,
      accept: "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
    });
    if (!img.contentType.startsWith("image/") && !/\.(jpe?g|png|webp|gif)(\?|$)/i.test(img.finalUrl)) {
      return null;
    }
    const mimeType = img.contentType.startsWith("image/")
      ? img.contentType.split(";")[0].trim()
      : "image/jpeg";
    return {
      mimeType,
      dataBase64: img.buffer.toString("base64"),
      byteLength: img.buffer.byteLength,
      canStoreInRepo:
        img.buffer.byteLength <= MAX_STORABLE_IMAGE_BYTES &&
        ["image/jpeg", "image/png", "image/webp"].includes(mimeType),
      sourceUrl: img.finalUrl,
    };
  } catch {
    return null;
  }
}

async function fetchYouTubeMetadata(canonicalWatchUrl) {
  const info = { title: "", author: "", description: "", thumbnailUrl: "" };
  try {
    const oembedUrl = `https://www.youtube.com/oembed?url=${encodeURIComponent(canonicalWatchUrl)}&format=json`;
    const oe = await safeFetchBuffer(oembedUrl, { maxBytes: 100_000, accept: "application/json" });
    const data = JSON.parse(oe.buffer.toString("utf8"));
    info.title = data.title || "";
    info.author = data.author_name || "";
    info.thumbnailUrl = data.thumbnail_url || "";
  } catch {
    // ignore oEmbed failure
  }

  try {
    const page = await safeFetchBuffer(canonicalWatchUrl, {
      maxBytes: MAX_HTML_BYTES,
      accept: "text/html",
    });
    const html = page.buffer.toString("utf8");
    const descMatch = /"shortDescription":"((?:\\.|[^"\\])*)"/.exec(html);
    if (descMatch) {
      try {
        info.description = JSON.parse(`"${descMatch[1]}"`);
      } catch {
        info.description = descMatch[1].replace(/\\n/g, "\n");
      }
    } else {
      const meta = extractMetaTags(html);
      info.description = meta["og:description"] || meta.description || "";
      if (!info.title) info.title = meta["og:title"] || meta.title || "";
    }
  } catch {
    // ignore HTML metadata failure
  }

  return info;
}

async function fetchTikTokSignals(rawUrl) {
  const out = {
    finalUrl: rawUrl,
    caption: "",
    author: "",
    stickersText: [],
    thumbnailUrl: "",
    videoDownloadUrl: "",
  };

  // Resolve short links (vm.tiktok.com / vt.tiktok.com) and inspect hydration JSON if available
  try {
    const page = await safeFetchBuffer(rawUrl, { maxBytes: MAX_HTML_BYTES, accept: "text/html" });
    out.finalUrl = page.finalUrl;
    const html = page.buffer.toString("utf8");
    const meta = extractMetaTags(html);
    out.caption = meta["og:description"] || meta.description || "";
    out.thumbnailUrl = meta["og:image"] || "";

    const uniMatch =
      /<script[^>]+id=["']__UNIVERSAL_DATA_FOR_REHYDRATION__["'][^>]*>([\s\S]*?)<\/script>/i.exec(html);
    if (uniMatch) {
      try {
        const json = JSON.parse(uniMatch[1]);
        const item =
          json?.__DEFAULT_SCOPE__?.["webapp.video-detail"]?.itemInfo?.itemStruct || null;
        if (item) {
          if (item.desc) out.caption = item.desc;
          if (item.author?.nickname) out.author = item.author.nickname;
          if (Array.isArray(item.stickersOnItem)) {
            out.stickersText = item.stickersOnItem
              .flatMap((s) => (Array.isArray(s?.stickerText) ? s.stickerText : []))
              .filter(Boolean);
          }
          if (item.video?.cover && !out.thumbnailUrl) {
            out.thumbnailUrl = item.video.cover;
          }
          if (item.video?.playAddr || item.video?.downloadAddr) {
            out.videoDownloadUrl = item.video.playAddr || item.video.downloadAddr;
          }
        }
      } catch {
        // ignore hydration parse error
      }
    }
  } catch {
    // continue to oEmbed
  }

  // TikTok public oEmbed is very reliable for full caption + thumbnail
  try {
    const targetForOembed = out.finalUrl || rawUrl;
    const oe = await safeFetchBuffer(
      `https://www.tiktok.com/oembed?url=${encodeURIComponent(targetForOembed)}`,
      { maxBytes: 120_000, accept: "application/json" }
    );
    const data = JSON.parse(oe.buffer.toString("utf8"));
    if (data.title && data.title.length >= out.caption.length) {
      out.caption = data.title;
    }
    if (data.author_name && !out.author) out.author = data.author_name;
    if (data.thumbnail_url && !out.thumbnailUrl) out.thumbnailUrl = data.thumbnail_url;
  } catch {
    // ignore
  }

  return out;
}

async function fetchInstagramSignals(rawUrl, igInfo) {
  const out = {
    caption: "",
    title: "",
    imageUrl: "",
    videoUrl: "",
  };

  // Public embed endpoint often contains caption & media on public posts without JS
  try {
    const embedUrl = `https://www.instagram.com/p/${encodeURIComponent(igInfo.code)}/embed/captioned/`;
    const embedRes = await safeFetchBuffer(embedUrl, { maxBytes: MAX_HTML_BYTES, accept: "text/html" });
    const html = embedRes.buffer.toString("utf8");
    const captionMatch = /class=["']Caption["'][^>]*>([\s\S]*?)<\/div>/i.exec(html);
    if (captionMatch) {
      out.caption = decodeHtmlEntities(
        captionMatch[1]
          .replace(/<br\s*\/?>/gi, "\n")
          .replace(/<[^>]+>/g, " ")
          .replace(/[ \t]+/g, " ")
          .trim()
      );
    }
    const imgMatch = /class=["']EmbeddedMediaImage["'][^>]+src=["']([^"']+)["']/i.exec(html);
    if (imgMatch) {
      out.imageUrl = decodeHtmlEntities(imgMatch[1]);
    }
  } catch {
    // ignore embed failure
  }

  try {
    const mainRes = await safeFetchBuffer(rawUrl, { maxBytes: MAX_HTML_BYTES, accept: "text/html" });
    const html = mainRes.buffer.toString("utf8");
    const meta = extractMetaTags(html);
    out.title = meta["og:title"] || meta.title || "";
    const metaDesc = meta["og:description"] || meta.description || "";
    if (metaDesc && metaDesc.length > out.caption.length) {
      out.caption = metaDesc;
    }
    if (!out.imageUrl) {
      out.imageUrl = meta["og:image"] || "";
    }
    if (!out.videoUrl) {
      out.videoUrl = meta["og:video:secure_url"] || meta["og:video"] || "";
    }
  } catch {
    // ignore
  }

  return out;
}

/* ---------------- Gemini Files API Upload for Large Videos ---------------- */

async function uploadVideoToGeminiFiles(apiKey, buffer, mimeType) {
  const startRes = await fetch(
    `https://generativelanguage.googleapis.com/upload/v1beta/files?key=${encodeURIComponent(apiKey)}`,
    {
      method: "POST",
      headers: {
        "X-Goog-Upload-Protocol": "resumable",
        "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": String(buffer.byteLength),
        "X-Goog-Upload-Header-Content-Type": mimeType,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ file: { display_name: "recette-video-import" } }),
    }
  );

  if (!startRes.ok) {
    throw new Error(`Échec initialisation vidéo Gemini (${startRes.status})`);
  }

  const uploadUrl = startRes.headers.get("x-goog-upload-url");
  if (!uploadUrl) {
    throw new Error("URL de téléversement Gemini manquante.");
  }

  const uploadRes = await fetch(uploadUrl, {
    method: "POST",
    headers: {
      "Content-Length": String(buffer.byteLength),
      "X-Goog-Upload-Offset": "0",
      "X-Goog-Upload-Command": "upload, finalize",
    },
    body: buffer,
  });

  if (!uploadRes.ok) {
    throw new Error(`Échec envoi vidéo Gemini (${uploadRes.status})`);
  }

  const info = await uploadRes.json();
  const fileObj = info.file || info;
  const fileName = fileObj.name;
  const fileUri = fileObj.uri;

  // Poll until ACTIVE (max ~22s)
  for (let i = 0; i < 15; i++) {
    const stRes = await fetch(
      `https://generativelanguage.googleapis.com/v1beta/${fileName}?key=${encodeURIComponent(apiKey)}`
    );
    if (stRes.ok) {
      const st = await stRes.json();
      if (st.state === "ACTIVE") {
        return { fileName, fileUri, mimeType };
      }
      if (st.state === "FAILED") {
        throw new Error("Gemini n'a pas pu décoder ce fichier vidéo.");
      }
    }
    await new Promise((r) => setTimeout(r, 1500));
  }

  throw new Error("La vidéo est trop longue à traiter en direct.");
}

async function deleteGeminiFileQuietly(apiKey, fileName) {
  if (!fileName) return;
  try {
    await fetch(
      `https://generativelanguage.googleapis.com/v1beta/${fileName}?key=${encodeURIComponent(apiKey)}`,
      { method: "DELETE" }
    );
  } catch {
    // ignore cleanup errors
  }
}

/* ---------------- Gemini Structured Recipe Extraction ---------------- */

const EXTRACTION_PROMPT = `Tu es un extracteur de recettes de cuisine ultra-rigoureux pour le Carnet de Recettes de Myriam.
Analyse uniquement le contenu fourni (texte de page web, image, PDF ou vidéo/audio) et extrais la recette en français au format JSON strict suivant :

{
  "found_recipe": true,
  "title": "Titre de la recette",
  "category": "Gâteaux & Pâtisseries | Biscuits & Goûters | Crèmes, Glaces & Desserts | Pâtes, Brioches & Pains | Entrées, Quiches & Tartes salées | Plats salés | Sauces, Confitures & Bases | Boissons | Autre",
  "appliance": "Four | Thermomix | KitchenAid | Machine à pain | Airfryer | Casserole / Poêle | Sans cuisson | null",
  "servings": "ex: '4 personnes' ou '12 biscuits' ou null",
  "prep_time": "ex: '15 min' ou null",
  "cook_time": "ex: '30 min' ou null",
  "rest_time": "ex: '1 h' ou null",
  "temperature": "ex: '180°C' ou null",
  "ingredients": ["liste exacte des ingrédients avec leurs quantités, utiliser '## Sous-partie' si plusieurs parties"],
  "steps": ["étapes de préparation claires et fidèles dans l'ordre"],
  "notes": ["astuces ou précisions mentionnées dans la source"],
  "tags": ["mots-clés utiles en minuscules"],
  "status": "complete | a_verifier | incomplete",
  "issues": ["liste en français simple des informations absentes ou incertaines dans la source, [] si tout est complet"],
  "reason_if_not_found": "explication simple si aucune recette n'est présente dans la source"
}

RÈGLES ABSOLUES (ZÉRO INVENTION) :
1. N'invente JAMAIS un ingrédient, une quantité, un temps de cuisson, une température ou une étape qui n'est pas explicitement écrit, affiché à l'écran ou dit à l'oral dans la source.
2. Si c'est une vidéo : écoute attentivement la voix ET lis tous les textes incrustés à l'écran ainsi que la description fournie. Si une quantité n'est ni dite ni écrite, écris simplement le nom de l'ingrédient sans quantité inventée, mets status à "a_verifier" (ou "incomplete" s'il manque les étapes ou presque toutes les quantités) et signale-le dans "issues".
3. Si la source est en langue étrangère (anglais, espagnol, italien, arabe…), traduis fidèlement la recette en français naturel (en gardant ou convertissant clairement les unités si elles sont explicites, sans inventer).
4. Si la source ne contient aucune recette (page de connexion bloquée, erreur, sujet sans rapport), mets "found_recipe": false et explique pourquoi simplement dans "reason_if_not_found".
5. Réponds UNIQUEMENT avec l'objet JSON valide, sans texte autour.`;

function parseJsonFromModelText(rawText) {
  if (!rawText) return null;
  const trimmed = rawText.trim();
  const fenced = /```(?:json)?\s*([\s\S]*?)```/i.exec(trimmed);
  const candidate = fenced ? fenced[1].trim() : trimmed;
  try {
    return JSON.parse(candidate);
  } catch {
    const start = candidate.indexOf("{");
    const end = candidate.lastIndexOf("}");
    if (start !== -1 && end > start) {
      try {
        return JSON.parse(candidate.slice(start, end + 1));
      } catch {
        return null;
      }
    }
    return null;
  }
}

async function runGeminiExtractionCall({ apiKey, model, parts, useUrlContext = false }) {
  const endpoint = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(
    model
  )}:generateContent?key=${encodeURIComponent(apiKey)}`;

  const payload = {
    contents: [{ role: "user", parts }],
    generationConfig: {
      temperature: 0.1,
      ...(useUrlContext ? {} : { responseMimeType: "application/json" }),
    },
  };

  if (useUrlContext) {
    payload.tools = [{ url_context: {} }];
  }

  const res = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`Erreur analyse Gemini (${res.status}) : ${errText.slice(0, 240)}`);
  }

  const data = await res.json();
  const text = (data.candidates?.[0]?.content?.parts || [])
    .map((p) => p.text || "")
    .join("")
    .trim();
  return parseJsonFromModelText(text);
}

const GEMINI_CONVERSATION_PROMPT_ADDON = `
CONTEXTE PARTICULIER — DISCUSSION PARTAGÉE GEMINI :
Cette source est une discussion entre Myriam et Gemini pour chercher et mettre au point une recette.
1. Lis les échanges dans l'ordre chronologique du début à la fin : retiens la VERSION FINALE de la recette choisie par Myriam, en intégrant fidèlement tous les ajustements validés au fil de la discussion (changement de quantités, nombre de personnes, remplacement d'un ingrédient, mode ou durée de cuisson).
2. Ignore les formules de politesse et le bavardage (« Bien sûr ! », « Veux-tu une autre idée ? »), mais conserve les vraies astuces culinaires utiles dans "notes".
3. Si toutes les quantités et étapes de la recette finale figurent dans la discussion Gemini, mets "status": "complete" et "issues": [].
4. Si d'autres recettes distinctes ont aussi été proposées ou détaillées dans la même discussion, ajoute un champ optionnel "other_recipes_mentioned": ["Titre autre recette 1", ...] (mets [] s'il n'y en a qu'une).`;

async function extractFromGeminiUrlInfo(geminiInfo, { apiKey, model }) {
  if (geminiInfo.kind === "private_app") {
    return {
      source_url: null,
      source_type: "gemini",
      source_platform: "Gemini",
      source_title: "Gemini",
      extracted_recipe: {
        found_recipe: false,
        reason_if_not_found:
          "Ce lien pointe vers ta fenêtre privée Gemini. Touche plutôt le bouton « Copier » en bas de la réponse de Gemini (puis « Coller depuis Gemini » ici), ou utilise « Partager » dans l'application Gemini.",
      },
      fetchedImage: null,
    };
  }

  const convo = await fetchGeminiSharedConversation(geminiInfo.shareId);
  if (convo?.notFound) {
    return {
      source_url: null,
      source_type: "gemini",
      source_platform: "Gemini",
      source_title: "Gemini",
      extracted_recipe: {
        found_recipe: false,
        reason_if_not_found:
          "Ce lien de partage Gemini n'est plus actif (ou a été supprimé). Tu peux simplement toucher « Copier » sous la recette dans Gemini puis « Coller depuis Gemini » ici !",
      },
      fetchedImage: null,
    };
  }

  if (convo?.transcript) {
    const extracted = await runGeminiExtractionCall({
      apiKey,
      model,
      parts: [
        {
          text: [
            EXTRACTION_PROMPT,
            GEMINI_CONVERSATION_PROMPT_ADDON,
            "\nSOURCE : Discussion Gemini partagée",
            convo.title ? `Titre de la discussion : ${convo.title}` : "",
            `Nombre d'échanges : ${convo.turnCount}`,
            `\nTRANSCRIPTION COMPLÈTE DE LA DISCUSSION :\n${convo.transcript}`,
          ]
            .filter(Boolean)
            .join("\n"),
        },
      ],
    });

    // Privacy by design: never persist the shared conversation URL in public recipes.json
    return {
      source_url: null,
      source_type: "gemini",
      source_platform: "Gemini",
      source_title: "Gemini",
      extracted_recipe: extracted,
      fetchedImage: null,
    };
  }

  // Fallback if Google ever changes the batchexecute RPC format
  try {
    const viaUrlContext = await runGeminiExtractionCall({
      apiKey,
      model,
      useUrlContext: true,
      parts: [
        {
          text: `${EXTRACTION_PROMPT}\n${GEMINI_CONVERSATION_PROMPT_ADDON}\n\nLis cette discussion partagée Gemini et extrais la recette retenue : ${geminiInfo.canonicalUrl}`,
        },
      ],
    });
    if (viaUrlContext?.found_recipe) {
      return {
        source_url: null,
        source_type: "gemini",
        source_platform: "Gemini",
        source_title: "Gemini",
        extracted_recipe: viaUrlContext,
        fetchedImage: null,
      };
    }
  } catch {
    // fall through to clear user guidance
  }

  return {
    source_url: null,
    source_type: "gemini",
    source_platform: "Gemini",
    source_title: "Gemini",
    extracted_recipe: {
      found_recipe: false,
      reason_if_not_found:
        "Je n'ai pas pu lire ce lien Gemini directement. Touche simplement l'icône « Copier » en bas de la réponse dans Gemini, puis le bouton « Coller depuis Gemini » dans le carnet !",
    },
    fetchedImage: null,
  };
}

/**
 * Main entry point: inspect a public URL (Gemini shared chat, web text/blog, direct image, PDF, YouTube, TikTok, Instagram, or direct video)
 * and extract a faithful structured recipe + optional storable image.
 */
export async function extractRecipeFromUrl(rawUrl, { apiKey, model = "gemini-flash-latest" } = {}) {
  if (!apiKey) {
    throw new Error("Clé GEMINI_API_KEY manquante pour analyser le lien.");
  }

  const parsedUrl = await assertSafePublicUrl(rawUrl);
  const cleanInputUrl = parsedUrl.toString();

  // 0. Google Gemini shared conversation (`g.co/gemini/share/...` or `gemini.google.com/share/...`)
  const geminiInfo = parseGeminiUrlInfo(cleanInputUrl);
  if (geminiInfo) {
    return extractFromGeminiUrlInfo(geminiInfo, { apiKey, model });
  }

  // 1. YouTube & YouTube Shorts (native Gemini video understanding + full description metadata)
  const ytId = parseYouTubeVideoId(cleanInputUrl);
  if (ytId) {
    const canonicalYt = `https://www.youtube.com/watch?v=${ytId}`;
    const ytMeta = await fetchYouTubeMetadata(canonicalYt);
    const thumbImg = await fetchOptionalImage(ytMeta.thumbnailUrl);

    const contextText = [
      EXTRACTION_PROMPT,
      `\nSOURCE : Vidéo YouTube (${canonicalYt})`,
      ytMeta.title ? `Titre YouTube : ${ytMeta.title}` : "",
      ytMeta.author ? `Chaîne : ${ytMeta.author}` : "",
      ytMeta.description ? `Description écrite sous la vidéo :\n${ytMeta.description.slice(0, 12_000)}` : "",
    ]
      .filter(Boolean)
      .join("\n");

    let extracted = null;
    try {
      extracted = await runGeminiExtractionCall({
        apiKey,
        model,
        parts: [
          {
            fileData: {
              mimeType: "video/mp4",
              fileUri: canonicalYt,
            },
          },
          { text: contextText },
        ],
      });
    } catch {
      // Fallback if video is unlisted/age-gated: analyze written description + thumbnail
      if (ytMeta.description || ytMeta.title) {
        const fallbackParts = [{ text: contextText }];
        if (thumbImg) {
          fallbackParts.push({
            inline_data: { mime_type: thumbImg.mimeType, data: thumbImg.dataBase64 },
          });
        }
        extracted = await runGeminiExtractionCall({ apiKey, model, parts: fallbackParts });
      }
    }

    return {
      source_url: canonicalYt,
      source_type: "video",
      source_platform: "YouTube",
      source_title: ytMeta.title || extracted?.title || "Vidéo YouTube",
      extracted_recipe: extracted,
      fetchedImage: thumbImg?.canStoreInRepo ? thumbImg : null,
    };
  }

  // 2. TikTok video link
  if (isTikTokUrl(cleanInputUrl)) {
    const tt = await fetchTikTokSignals(cleanInputUrl);
    const thumbImg = await fetchOptionalImage(tt.thumbnailUrl);
    const parts = [];
    let uploadedGeminiFile = null;

    // Try downloading video stream if publicly exposed and compact
    if (tt.videoDownloadUrl) {
      try {
        const vid = await safeFetchBuffer(tt.videoDownloadUrl, {
          maxBytes: MAX_INLINE_VIDEO_BYTES,
          accept: "video/*,*/*",
          headers: { Referer: "https://www.tiktok.com/" },
        });
        if (!vid.truncated && vid.buffer.byteLength > 10_000 && vid.contentType.startsWith("video/")) {
          parts.push({
            inline_data: {
              mime_type: vid.contentType.split(";")[0].trim() || "video/mp4",
              data: vid.buffer.toString("base64"),
            },
          });
        }
      } catch {
        // ignore if CDN requires signed cookies
      }
    }

    if (parts.length === 0 && thumbImg) {
      parts.push({
        inline_data: { mime_type: thumbImg.mimeType, data: thumbImg.dataBase64 },
      });
    }

    if (!tt.caption && tt.stickersText.length === 0 && parts.length === 0) {
      return {
        source_url: tt.finalUrl || cleanInputUrl,
        source_type: "video",
        source_platform: "TikTok",
        extracted_recipe: {
          found_recipe: false,
          reason_if_not_found:
            "TikTok bloque la lecture directe de cette vidéo sans connexion. Tu peux copier la description de la vidéo ou envoyer une capture d'écran dans la discussion.",
        },
        fetchedImage: null,
      };
    }

    parts.push({
      text: [
        EXTRACTION_PROMPT,
        `\nSOURCE : Vidéo TikTok (${tt.finalUrl || cleanInputUrl})`,
        tt.author ? `Auteur : ${tt.author}` : "",
        tt.caption ? `Description / Légende TikTok :\n${tt.caption}` : "",
        tt.stickersText.length ? `Textes affichés sur la vidéo :\n${tt.stickersText.join("\n")}` : "",
      ]
        .filter(Boolean)
        .join("\n"),
    });

    try {
      const extracted = await runGeminiExtractionCall({ apiKey, model, parts });
      return {
        source_url: tt.finalUrl || cleanInputUrl,
        source_type: "video",
        source_platform: "TikTok",
        source_title: extracted?.title || (tt.author ? `TikTok ${tt.author}` : "Vidéo TikTok"),
        extracted_recipe: extracted,
        fetchedImage: thumbImg?.canStoreInRepo ? thumbImg : null,
      };
    } finally {
      if (uploadedGeminiFile) {
        await deleteGeminiFileQuietly(apiKey, uploadedGeminiFile.fileName);
      }
    }
  }

  // 3. Instagram Reel / Post
  const igInfo = parseInstagramShortcode(cleanInputUrl);
  if (igInfo) {
    const ig = await fetchInstagramSignals(cleanInputUrl, igInfo);
    const thumbImg = await fetchOptionalImage(ig.imageUrl);
    const parts = [];

    if (ig.videoUrl) {
      try {
        const vid = await safeFetchBuffer(ig.videoUrl, {
          maxBytes: MAX_INLINE_VIDEO_BYTES,
          accept: "video/*,*/*",
        });
        if (!vid.truncated && vid.contentType.startsWith("video/")) {
          parts.push({
            inline_data: {
              mime_type: vid.contentType.split(";")[0].trim() || "video/mp4",
              data: vid.buffer.toString("base64"),
            },
          });
        }
      } catch {
        // fallback to caption + image
      }
    }

    if (thumbImg) {
      parts.push({
        inline_data: { mime_type: thumbImg.mimeType, data: thumbImg.dataBase64 },
      });
    }

    if (!ig.caption && parts.length === 0) {
      return {
        source_url: cleanInputUrl,
        source_type: igInfo.kind === "p" ? "image" : "video",
        source_platform: "Instagram",
        extracted_recipe: {
          found_recipe: false,
          reason_if_not_found:
            "Instagram demande une connexion pour lire cette publication. Tu peux simplement coller le texte de la publication ici ou envoyer une capture d'écran !",
        },
        fetchedImage: null,
      };
    }

    parts.push({
      text: [
        EXTRACTION_PROMPT,
        `\nSOURCE : Publication Instagram (${cleanInputUrl})`,
        ig.title ? `Titre : ${ig.title}` : "",
        ig.caption ? `Légende complète Instagram :\n${ig.caption}` : "",
      ]
        .filter(Boolean)
        .join("\n"),
    });

    const extracted = await runGeminiExtractionCall({ apiKey, model, parts });
    return {
      source_url: cleanInputUrl,
      source_type: igInfo.kind === "p" ? "image" : "video",
      source_platform: "Instagram",
      source_title: extracted?.title || ig.title || "Publication Instagram",
      extracted_recipe: extracted,
      fetchedImage: thumbImg?.canStoreInRepo ? thumbImg : null,
    };
  }

  // 4. Generic URL: inspect actual Content-Type (HTML page, direct Image, direct Video, or PDF)
  let response;
  try {
    response = await safeFetchBuffer(cleanInputUrl, {
      maxBytes: MAX_FILE_API_VIDEO_BYTES,
      accept:
        "text/html,application/xhtml+xml,application/pdf,image/*,video/*;q=0.9,*/*;q=0.8",
    });
  } catch (fetchErr) {
    // If direct HTTP fetch was blocked (e.g. 403 anti-bot on a recipe blog), try Gemini's url_context tool
    try {
      const viaUrlContext = await runGeminiExtractionCall({
        apiKey,
        model,
        useUrlContext: true,
        parts: [
          {
            text: `${EXTRACTION_PROMPT}\n\nLis attentivement cette page web et extrais la recette qui s'y trouve : ${cleanInputUrl}`,
          },
        ],
      });
      if (viaUrlContext) {
        return {
          source_url: cleanInputUrl,
          source_type: "web",
          source_title: viaUrlContext.title || parsedUrl.hostname,
          extracted_recipe: viaUrlContext,
          fetchedImage: null,
        };
      }
    } catch {
      // fall through to original error
    }
    throw new Error(
      `Je n'ai pas pu ouvrir ce lien (${fetchErr.message}). Si le site est protégé, tu peux envoyer une capture d'écran ou coller le texte de la recette.`
    );
  }

  const ct = response.contentType.split(";")[0].trim();
  const finalUrl = response.finalUrl;

  // Catch shortened links that redirected to a Gemini share / app URL
  const redirectedGeminiInfo = parseGeminiUrlInfo(finalUrl);
  if (redirectedGeminiInfo) {
    return extractFromGeminiUrlInfo(redirectedGeminiInfo, { apiKey, model });
  }

  // 4a. Direct Image URL
  if (ct.startsWith("image/") || /\.(jpe?g|png|webp|gif)(\?|$)/i.test(finalUrl)) {
    if (response.buffer.byteLength > MAX_IMAGE_BYTES) {
      throw new Error("Cette image est trop lourde (plus de 8 Mo).");
    }
    const mimeType = ct.startsWith("image/") ? ct : "image/jpeg";
    const base64 = response.buffer.toString("base64");
    const extracted = await runGeminiExtractionCall({
      apiKey,
      model,
      parts: [
        { inline_data: { mime_type: mimeType, data: base64 } },
        { text: `${EXTRACTION_PROMPT}\n\nSOURCE : Image en ligne (${finalUrl}). Lis tout le texte visible sur l'image.` },
      ],
    });
    const imgObj = {
      mimeType,
      dataBase64: base64,
      byteLength: response.buffer.byteLength,
      canStoreInRepo:
        response.buffer.byteLength <= MAX_STORABLE_IMAGE_BYTES &&
        ["image/jpeg", "image/png", "image/webp"].includes(mimeType),
      sourceUrl: finalUrl,
    };
    return {
      source_url: finalUrl,
      source_type: "image",
      source_title: extracted?.title || "Image de recette",
      extracted_recipe: extracted,
      fetchedImage: imgObj.canStoreInRepo ? imgObj : null,
    };
  }

  // 4b. Direct Video URL (.mp4, .webm, .mov, etc.)
  if (ct.startsWith("video/") || /\.(mp4|mov|webm|m4v)(\?|$)/i.test(finalUrl)) {
    if (response.truncated) {
      throw new Error("Cette vidéo dépasse la taille maximale supportée (38 Mo).");
    }
    const mimeType = ct.startsWith("video/") ? ct : "video/mp4";
    let uploadedFile = null;
    try {
      const videoPart =
        response.buffer.byteLength <= MAX_INLINE_VIDEO_BYTES
          ? {
              inline_data: {
                mime_type: mimeType,
                data: response.buffer.toString("base64"),
              },
            }
          : (() => null)();

      let parts;
      if (videoPart) {
        parts = [
          videoPart,
          {
            text: `${EXTRACTION_PROMPT}\n\nSOURCE : Vidéo en ligne (${finalUrl}). Écoute l'audio et lis les textes à l'écran.`,
          },
        ];
      } else {
        uploadedFile = await uploadVideoToGeminiFiles(apiKey, response.buffer, mimeType);
        parts = [
          {
            fileData: {
              mimeType: uploadedFile.mimeType,
              fileUri: uploadedFile.fileUri,
            },
          },
          {
            text: `${EXTRACTION_PROMPT}\n\nSOURCE : Vidéo en ligne (${finalUrl}). Écoute l'audio et lis les textes à l'écran.`,
          },
        ];
      }

      const extracted = await runGeminiExtractionCall({ apiKey, model, parts });
      return {
        source_url: finalUrl,
        source_type: "video",
        source_title: extracted?.title || "Vidéo de recette",
        extracted_recipe: extracted,
        fetchedImage: null,
      };
    } finally {
      if (uploadedFile) {
        await deleteGeminiFileQuietly(apiKey, uploadedFile.fileName);
      }
    }
  }

  // 4c. PDF Recipe Sheet
  if (ct === "application/pdf" || /\.pdf(\?|$)/i.test(finalUrl)) {
    if (response.buffer.byteLength > MAX_PDF_BYTES) {
      throw new Error("Ce document PDF est trop volumineux (plus de 10 Mo).");
    }
    const extracted = await runGeminiExtractionCall({
      apiKey,
      model,
      parts: [
        {
          inline_data: {
            mime_type: "application/pdf",
            data: response.buffer.toString("base64"),
          },
        },
        { text: `${EXTRACTION_PROMPT}\n\nSOURCE : Fiche recette PDF (${finalUrl}).` },
      ],
    });
    return {
      source_url: finalUrl,
      source_type: "pdf",
      source_title: extracted?.title || "Fiche PDF",
      extracted_recipe: extracted,
      fetchedImage: null,
    };
  }

  // 4d. HTML / Text Web Page (Marmiton, 750g, blogs, Pinterest, Facebook, etc.)
  const html = response.buffer.subarray(0, MAX_HTML_BYTES).toString("utf8");
  const signals = parseHtmlRecipeSignals(html, finalUrl);
  const leadImage = await fetchOptionalImage(signals.leadImageUrl);

  // If the HTML page embeds a direct video (e.g. og:video on a social/recipe video post) and little text
  let inlineOgVideoPart = null;
  if (signals.leadVideoUrl && !signals.structuredRecipe) {
    try {
      const vid = await safeFetchBuffer(signals.leadVideoUrl, {
        maxBytes: MAX_INLINE_VIDEO_BYTES,
        accept: "video/*,*/*",
      });
      if (!vid.truncated && vid.contentType.startsWith("video/")) {
        inlineOgVideoPart = {
          inline_data: {
            mime_type: vid.contentType.split(";")[0].trim() || "video/mp4",
            data: vid.buffer.toString("base64"),
          },
        };
      }
    } catch {
      // ignore if og:video is an HTML player page rather than a stream
    }
  }

  // If HTML is an empty JS shell (< 200 chars, no JSON-LD, no media), fallback to Gemini url_context
  if (
    !signals.structuredRecipe &&
    !inlineOgVideoPart &&
    !leadImage &&
    signals.readableText.length < 200 &&
    !(signals.meta["og:description"] || signals.meta.description)
  ) {
    try {
      const viaUrlContext = await runGeminiExtractionCall({
        apiKey,
        model,
        useUrlContext: true,
        parts: [
          {
            text: `${EXTRACTION_PROMPT}\n\nLis cette page web et extrais la recette qui s'y trouve : ${finalUrl}`,
          },
        ],
      });
      if (viaUrlContext) {
        return {
          source_url: finalUrl,
          source_type: "web",
          source_title: viaUrlContext.title || signals.meta.title || parsedUrl.hostname,
          extracted_recipe: viaUrlContext,
          fetchedImage: null,
        };
      }
    } catch {
      // continue
    }
  }

  const parts = [];
  if (inlineOgVideoPart) {
    parts.push(inlineOgVideoPart);
  } else if (leadImage && !signals.structuredRecipe) {
    // Include lead image for Vision when there's no JSON-LD (e.g. Pinterest infographic / photo post!)
    parts.push({
      inline_data: {
        mime_type: leadImage.mimeType,
        data: leadImage.dataBase64,
      },
    });
  }

  const textBlocks = [
    EXTRACTION_PROMPT,
    `\nSOURCE : Page web (${finalUrl})`,
    signals.meta["og:title"] || signals.meta.title
      ? `Titre de la page : ${signals.meta["og:title"] || signals.meta.title}`
      : "",
    signals.meta["og:description"] || signals.meta.description
      ? `Résumé meta : ${signals.meta["og:description"] || signals.meta.description}`
      : "",
    signals.structuredRecipe
      ? `Données structurées Recipe détectées sur la page :\n${JSON.stringify(
          signals.structuredRecipe,
          null,
          2
        )}`
      : "",
    signals.readableText ? `Texte lisible de la page :\n${signals.readableText}` : "",
  ].filter(Boolean);

  parts.push({ text: textBlocks.join("\n\n") });

  const extracted = await runGeminiExtractionCall({ apiKey, model, parts });
  const inferredType = inlineOgVideoPart
    ? "video"
    : !signals.structuredRecipe && signals.readableText.length < 300 && leadImage
      ? "image"
      : "web";

  return {
    source_url: finalUrl,
    source_type: inferredType,
    source_title:
      extracted?.title ||
      signals.structuredRecipe?.name ||
      signals.meta["og:title"] ||
      signals.meta.title ||
      parsedUrl.hostname,
    extracted_recipe: extracted,
    fetchedImage: leadImage?.canStoreInRepo ? leadImage : null,
  };
}
