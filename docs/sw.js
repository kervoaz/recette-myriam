const CACHE_NAME = "recettes-myriam-v7";
const SHARE_CACHE_NAME = "recettes-myriam-share-inbox-v1";
const MAX_SHARED_FILES = 4;

const CORE_ASSETS = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/apple-touch-icon.png",
  "./icons/icon.svg"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(CORE_ASSETS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((k) => k !== CACHE_NAME && k !== SHARE_CACHE_NAME)
          .map((k) => caches.delete(k))
      )
    ).then(() => self.clients.claim())
  );
});

async function handleShareTargetPost(req) {
  const scopeBase = self.registration?.scope || new URL("./", self.location.href).toString();
  try {
    const formData = await req.formData();
    const title = String(formData.get("share_title") || "");
    const text = String(formData.get("share_text") || "");
    const url = String(formData.get("share_url") || "");
    const rawFiles = formData.getAll("share_files") || [];
    const imageFiles = rawFiles
      .filter((f) => f && typeof f.arrayBuffer === "function" && f.size > 0)
      .slice(0, MAX_SHARED_FILES);

    await caches.delete(SHARE_CACHE_NAME);
    const shareCache = await caches.open(SHARE_CACHE_NAME);

    for (let i = 0; i < imageFiles.length; i++) {
      const file = imageFiles[i];
      const fileKey = new URL(`__shared_file_${i}__`, scopeBase).toString();
      await shareCache.put(
        fileKey,
        new Response(file, {
          headers: {
            "Content-Type": file.type || "image/jpeg",
            "X-File-Name": encodeURIComponent(file.name || `partage-${i + 1}.jpg`),
          },
        })
      );
    }

    const metaKey = new URL("__shared_payload__.json", scopeBase).toString();
    await shareCache.put(
      metaKey,
      new Response(
        JSON.stringify({
          ts: Date.now(),
          title,
          text,
          url,
          fileCount: imageFiles.length,
        }),
        { headers: { "Content-Type": "application/json; charset=utf-8" } }
      )
    );

    return Response.redirect(new URL("?shared=1", scopeBase).toString(), 303);
  } catch {
    return Response.redirect(scopeBase, 303);
  }
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Web Share Target POST receiver (unlimited text length + up to 4 shared screenshots/photos)
  if (req.method === "POST" && url.pathname.endsWith("/share-target")) {
    event.respondWith(handleShareTargetPost(req));
    return;
  }

  if (req.method !== "GET") return;

  // Never serve stale API state: network-first, no cache fallback for /api/*
  if (url.pathname.startsWith("/api/")) {
    event.respondWith(fetch(req));
    return;
  }

  // Images & icons: cache-first, populate on demand so viewed pages work offline in the kitchen
  if (url.pathname.includes("/images/") || url.pathname.includes("/icons/")) {
    event.respondWith(
      caches.match(req).then((cached) => {
        if (cached) return cached;
        return fetch(req).then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((c) => c.put(req, copy));
          }
          return res;
        });
      })
    );
    return;
  }

  // HTML / manifest: network-first with offline cache fallback
  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((c) => c.put(req, copy));
        }
        return res;
      })
      .catch(() => caches.match(req).then((cached) => cached || caches.match("./index.html")))
  );
});
