# MAP — Cartographie du Dépôt `recette-myriam`

## 1. Dépôt & Emplacements
- **Dépôt GitHub** : `https://github.com/kervoaz/recette-myriam`
- **Photos originales brutes** (hors dépôt, 39 `.jpg`, ~3 Mo chacune) : `C:\Users\zou\dev\ZOU\recette-myriam\Photos-1-001\`
- **Worktree actif** : `C:\Users\zou\orca\workspaces\recette-myriam\recette-myriam`

---

## 2. Arborescence du projet

| Chemin | Rôle |
| :--- | :--- |
| `docs/index.html` | Application web / PWA générée (données initiales embarquées + synchro live `/api/state` + assistant Gemini intégré) |
| `docs/manifest.webmanifest` | Manifeste PWA pour installation plein écran + `share_target` pour partage direct de liens depuis le téléphone |
| `docs/sw.js` | Service Worker PWA (consultation hors-ligne des recettes et photos, réseau-d'abord sur `/api/*`) |
| `docs/essai-ecoute.html` | Page d'essai temporaire de l'écoute continue Web Speech (`ADR-012`), non liée depuis le carnet, à supprimer ensuite |
| `docs/essai-live.html` | Page d'essai temporaire du mode cuisine vocal fluide via Gemini Live WebRTC (`ADR-014`), non liée depuis le carnet |
| `docs/icons/` | Icônes d'application PWA (SVG / PNG 192 & 512 + Apple Touch Icon) |
| `docs/images/page-001.jpg` … `page-115.jpg` | Copies redressées et optimisées web (max 1600 px, qualité 82) + photos ajoutées/importées via le chat |
| `data/recipes.json` | **Source de vérité des recettes** : les 128 recettes consolidées + nouvelles recettes importées (photo / URL texte, image, vidéo) |
| `data/site-config.json` | **Source de vérité de l'apparence** : titre, sous-titre, message d'accueil, thème/couleurs, taille de texte et CSS personnalisé |
| `data/mealie-export.json` | Export JSON-LD `schema.org/Recipe` (incluant `orgURL` / `isBasedOn`) : format d'échange standard. Nom historique, Mealie est abandonné (`ADR-011`) |
| `data/pages.json` / `data/batch_01..12.json` | Métadonnées des 115 pages et transcriptions OCR brutes |
| `a-verifier.md` | Rapport markdown des recettes à vérifier / incomplètes (maintenu à jour automatiquement) |
| `api/_lib/github.js` | Client GitHub API atomique (lecture, commits multi-fichiers via Git Data API, rollback du dernier commit assistant) |
| `api/_lib/url_importer.js` | Extracteur multimodal sécurisé (anti-SSRF) pour liens URL : pages web (`schema.org/Recipe` + texte + fallback `url_context`), images, PDF et vidéos (YouTube natif, TikTok, Instagram, vidéo directe) |
| `api/_lib/tools.js` | Définition et exécution des 10 outils métier (recettes, multi-photos, import URL, apparence du site, annulation) partagés entre Chat et MCP |
| `api/state.js` | `GET /api/state` : renvoie la dernière version de `recipes.json` + `site-config.json` en direct depuis GitHub |
| `api/chat.js` | `POST /api/chat` : authentification par `EDIT_PIN` + boucle *Function Calling* Gemini (`gemini-2.5-flash`, texte & vision) |
| `api/live-token.js` | `POST /api/live-token` : authentification par `EDIT_PIN` + création de session vocale WebRTC `gemini-live-1` et jeton éphémère (`ADR-014`) |
| `api/mcp.js` | `POST /api/mcp` : serveur MCP *Streamable HTTP* exposant les mêmes outils pour intégration future Gemini Custom Apps |
| `vercel.json` | Configuration Vercel (`outputDirectory: "docs"`, fonctions serverless `api/*.js`) |
| `scripts/consolidate.py` | Script initial de consolidation des 5 lots OCR vers `data/recipes.json` |
| `scripts/sync_exports.py` | Régénère `data/mealie-export.json` et `a-verifier.md` à partir de `data/recipes.json` |
| `scripts/build_site.py` | Injecte `data/recipes.json` et `data/site-config.json` → génère `docs/index.html` et `docs/manifest.webmanifest` |
| `.github/workflows/rebuild-site.yml` | GitHub Action : à chaque modification de `data/` ou `scripts/`, régénère `docs/index.html` + exports |
| `project-brain/` | Cerveau projet (`AGENTS.md`, `PROJECT.md`, `MAP.md`, `STATUS.md`, `DECISIONS.md`, `notes.md`, `SESSIONS/`) |

---

## 3. Flux de données (PWA + Assistant Gemini)

```text
Myriam (PWA mobile : texte / voix / photo)
   │  POST /api/chat (avec EDIT_PIN)
   ▼
Vercel Serverless (api/chat.js) ◄──► Gemini 2.5 Flash (Function Calling + Vision, zéro invention)
   │  Commit Git atomique via GitHub API
   ▼
GitHub (kervoaz/recette-myriam : data/recipes.json, data/site-config.json, docs/images/*)
   ├──► GET /api/state ──► Mise à jour immédiate (~2 s) sur l'écran de Myriam
   └──► GitHub Action (rebuild-site.yml) ──► Régénère docs/index.html + mealie-export.json + a-verifier.md
```
