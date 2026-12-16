import { loadRepoState } from "./_lib/github.js";

export default async function handler(req, res) {
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET");
    return res.status(405).json({ error: "Méthode non autorisée" });
  }

  try {
    const state = await loadRepoState();
    res.setHeader("Cache-Control", "no-store, max-age=0");
    return res.status(200).json({
      ok: true,
      recipes: state.recipes,
      siteConfig: state.siteConfig,
      headSha: state.headSha,
      canUndo: state.canUndo,
      lastCommitMessage: state.lastCommitMessage,
      source: state.source,
    });
  } catch (err) {
    return res.status(500).json({
      ok: false,
      error: "Impossible de charger la dernière version du carnet.",
      detail: err.message,
    });
  }
}
