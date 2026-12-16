import crypto from "node:crypto";
import fs from "node:fs/promises";
import path from "node:path";

const ASSISTANT_PREFIX = "✨ [Assistant Myriam]";
const REVERT_PREFIX = "↩️ [Assistant Myriam]";

export function getRepoConfig() {
  return {
    owner: process.env.GITHUB_OWNER || "kervoaz",
    repo: process.env.GITHUB_REPO || "recette-myriam",
    branch: process.env.GITHUB_BRANCH || "main",
    token: process.env.GITHUB_TOKEN || "",
    localFallback: process.env.ALLOW_LOCAL_FS === "1" && !process.env.GITHUB_TOKEN,
  };
}

export function verifyPin(providedPin) {
  const expected = String(process.env.EDIT_PIN || "").trim();
  if (!expected) {
    return { ok: false, reason: "EDIT_PIN non configuré sur le serveur." };
  }
  const candidate = String(providedPin || "").trim();
  if (!candidate) {
    return { ok: false, reason: "Code requis." };
  }
  const a = Buffer.from(candidate, "utf8");
  const b = Buffer.from(expected, "utf8");
  if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {
    return { ok: false, reason: "Code incorrect." };
  }
  return { ok: true };
}

async function ghFetch(endpoint, { method = "GET", token, body, accept } = {}) {
  const headers = {
    Accept: accept || "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "recette-myriam-pwa",
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(`https://api.github.com${endpoint}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`GitHub API ${method} ${endpoint} -> ${res.status}: ${errText.slice(0, 300)}`);
  }
  if (accept && accept.includes("raw")) {
    return res.text();
  }
  return res.json();
}

export async function loadRepoState() {
  const cfg = getRepoConfig();

  if (cfg.localFallback || !cfg.token) {
    // Local file fallback (works in local dev or read-only preview before GITHUB_TOKEN is set)
    try {
      const root = process.cwd();
      const [recipesRaw, configRaw] = await Promise.all([
        fs.readFile(path.join(root, "data", "recipes.json"), "utf8"),
        fs.readFile(path.join(root, "data", "site-config.json"), "utf8"),
      ]);
      if (!cfg.token && !cfg.localFallback) {
        // Still try public GitHub API if repo is public, fall back to bundled files on failure
        try {
          return await loadFromGitHub(cfg);
        } catch {
          return {
            recipes: JSON.parse(recipesRaw),
            siteConfig: JSON.parse(configRaw),
            headSha: "local",
            canUndo: false,
            lastCommitMessage: "",
            source: "bundled",
          };
        }
      }
      return {
        recipes: JSON.parse(recipesRaw),
        siteConfig: JSON.parse(configRaw),
        headSha: "local-dev",
        canUndo: false,
        lastCommitMessage: "",
        source: "local-fs",
      };
    } catch {
      return loadFromGitHub(cfg);
    }
  }

  return loadFromGitHub(cfg);
}

async function loadFromGitHub(cfg) {
  const commit = await ghFetch(
    `/repos/${cfg.owner}/${cfg.repo}/commits/${encodeURIComponent(cfg.branch)}`,
    { token: cfg.token }
  );
  const headSha = commit.sha;
  const lastCommitMessage = commit.commit?.message || "";
  const canUndo = lastCommitMessage.startsWith(ASSISTANT_PREFIX);

  const [recipesRaw, configRaw] = await Promise.all([
    ghFetch(
      `/repos/${cfg.owner}/${cfg.repo}/contents/data/recipes.json?ref=${headSha}`,
      { token: cfg.token, accept: "application/vnd.github.raw+json" }
    ),
    ghFetch(
      `/repos/${cfg.owner}/${cfg.repo}/contents/data/site-config.json?ref=${headSha}`,
      { token: cfg.token, accept: "application/vnd.github.raw+json" }
    ).catch(() => null),
  ]);

  return {
    recipes: JSON.parse(recipesRaw),
    siteConfig: configRaw ? JSON.parse(configRaw) : {},
    headSha,
    canUndo,
    lastCommitMessage,
    source: "github",
  };
}

/**
 * Commit multiple files atomically in a single Git commit.
 * files: Array<{ path: string, content: string, encoding?: "utf-8" | "base64" }>
 */
export async function commitFilesAtomically(files, summaryMessage) {
  const cfg = getRepoConfig();
  const fullMessage = `${ASSISTANT_PREFIX} ${summaryMessage}`;

  if (cfg.localFallback) {
    const root = process.cwd();
    for (const f of files) {
      const target = path.join(root, f.path);
      await fs.mkdir(path.dirname(target), { recursive: true });
      if (f.encoding === "base64") {
        await fs.writeFile(target, Buffer.from(f.content, "base64"));
      } else {
        await fs.writeFile(target, f.content, "utf8");
      }
    }
    return { commitSha: "local-dev", message: fullMessage, canUndo: false };
  }

  if (!cfg.token) {
    throw new Error("GITHUB_TOKEN manquant dans les variables d'environnement Vercel.");
  }

  const ref = await ghFetch(
    `/repos/${cfg.owner}/${cfg.repo}/git/ref/heads/${encodeURIComponent(cfg.branch)}`,
    { token: cfg.token }
  );
  const parentSha = ref.object.sha;

  const parentCommit = await ghFetch(
    `/repos/${cfg.owner}/${cfg.repo}/git/commits/${parentSha}`,
    { token: cfg.token }
  );
  const baseTreeSha = parentCommit.tree.sha;

  const treeEntries = await Promise.all(
    files.map(async (f) => {
      const blob = await ghFetch(`/repos/${cfg.owner}/${cfg.repo}/git/blobs`, {
        method: "POST",
        token: cfg.token,
        body: {
          content: f.content,
          encoding: f.encoding || "utf-8",
        },
      });
      return {
        path: f.path,
        mode: "100644",
        type: "blob",
        sha: blob.sha,
      };
    })
  );

  const newTree = await ghFetch(`/repos/${cfg.owner}/${cfg.repo}/git/trees`, {
    method: "POST",
    token: cfg.token,
    body: {
      base_tree: baseTreeSha,
      tree: treeEntries,
    },
  });

  const newCommit = await ghFetch(`/repos/${cfg.owner}/${cfg.repo}/git/commits`, {
    method: "POST",
    token: cfg.token,
    body: {
      message: fullMessage,
      tree: newTree.sha,
      parents: [parentSha],
    },
  });

  await ghFetch(
    `/repos/${cfg.owner}/${cfg.repo}/git/refs/heads/${encodeURIComponent(cfg.branch)}`,
    {
      method: "PATCH",
      token: cfg.token,
      body: { sha: newCommit.sha, force: false },
    }
  );

  return {
    commitSha: newCommit.sha,
    message: fullMessage,
    canUndo: true,
  };
}

/**
 * Safely revert the latest commit if and only if it was created by Assistant Myriam.
 */
export async function revertLastAssistantCommit() {
  const cfg = getRepoConfig();
  if (!cfg.token) {
    throw new Error("Annulation indisponible sans GITHUB_TOKEN.");
  }

  const headCommit = await ghFetch(
    `/repos/${cfg.owner}/${cfg.repo}/commits/${encodeURIComponent(cfg.branch)}`,
    { token: cfg.token }
  );
  const msg = headCommit.commit?.message || "";
  if (!msg.startsWith(ASSISTANT_PREFIX)) {
    return {
      reverted: false,
      reason: "La dernière modification enregistrée n'est pas une modification récente de l'assistant (ou a déjà été annulée).",
    };
  }

  const parentSha = headCommit.parents?.[0]?.sha;
  if (!parentSha) {
    return { reverted: false, reason: "Aucun état précédent trouvé." };
  }

  const parentGitCommit = await ghFetch(
    `/repos/${cfg.owner}/${cfg.repo}/git/commits/${parentSha}`,
    { token: cfg.token }
  );

  const cleanLabel = msg.replace(ASSISTANT_PREFIX, "").trim();
  const revertCommit = await ghFetch(`/repos/${cfg.owner}/${cfg.repo}/git/commits`, {
    method: "POST",
    token: cfg.token,
    body: {
      message: `${REVERT_PREFIX} Annulation de « ${cleanLabel} »`,
      tree: parentGitCommit.tree.sha,
      parents: [headCommit.sha],
    },
  });

  await ghFetch(
    `/repos/${cfg.owner}/${cfg.repo}/git/refs/heads/${encodeURIComponent(cfg.branch)}`,
    {
      method: "PATCH",
      token: cfg.token,
      body: { sha: revertCommit.sha, force: false },
    }
  );

  const freshState = await loadFromGitHub(cfg);
  return {
    reverted: true,
    undoneMessage: cleanLabel,
    commitSha: revertCommit.sha,
    state: freshState,
  };
}
