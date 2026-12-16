# CURRENT HANDOFF — Session du 2026-12-16 (Passe 3 : PWA & Assistant Gemini sur 128 recettes)

## 1. Accompli dans cette session
- **Cadrage & Architecture (`ADR-007`)** :
  - Vérifié que l'option *Custom Apps (MCP)* n'est pas encore activée sur le compte Gemini personnel de Myriam.
  - Retenu et implémenté une **vraie PWA tout-en-un sur Vercel** propulsée par l'API **Gemini (`gemini-2.5-flash`)** tout en conservant `kervoaz/recette-myriam` comme unique source de vérité (commits Git atomiques + endpoint `/api/mcp` déjà prêt pour l'avenir).
- **Frontend PWA & Design (`docs/`, `scripts/build_site.py`, `data/site-config.json`)** :
  - Ajout de `data/site-config.json` (titre, sous-titre, message d'accueil, 6 thèmes de couleurs prédéfinis + couleurs sur mesure, échelle typographique `normal`/`large`/`xlarge`, style de titres `serif`/`sans` et `custom_css`).
  - Génération des icônes PWA (`docs/icons/`), `docs/manifest.webmanifest` et Service Worker hors-ligne (`docs/sw.js`).
  - Intégration du tiroir de discussion dans `docs/index.html` : authentification par code PIN mémorisé, bouton direct *« Compléter cette recette en discutant »* sur les fiches à vérifier, dictée vocale (`fr-FR`), envoi de photo compressée automatiquement côté navigateur (max 1600 px JPEG), synchronisation live `/api/state` (~2 s) et bouton *« Annuler »*.
  - Audit qualité UI (`impeccable detect`) passé avec **0 anomalie**.
- **Backend Serverless Vercel (`api/`, `vercel.json`, `package.json`)** :
  - `api/_lib/github.js` : lecture directe sans cache CDN, commits multi-fichiers atomiques via Git Data API et annulation sécurisée du dernier commit assistant (`revertLastAssistantCommit`).
  - `api/_lib/tools.js` : 9 outils métier (`list_recipes`, `get_recipe`, `get_next_recipe_to_review`, `update_recipe`, `add_recipe`, `delete_recipe`, `get_site_config`, `update_site_config`, `revert_last_change`) avec support d'attachement des photos envoyées dans `docs/images/`.
  - `api/state.js`, `api/chat.js` (consigne stricte zéro jargon & zéro invention `ADR-004`) et `api/mcp.js` (MCP Streamable HTTP).
- **CI/CD & Outils (`rebuild-site.yml`, `sync_exports.py`, `dev_server.mjs`, `README.md`)** :
  - Workflow `.github/workflows/rebuild-site.yml` maintenant `docs/index.html`, `docs/manifest.webmanifest`, `data/mealie-export.json` et `a-verifier.md` synchronisés à chaque commit.
  - Serveur de développement local `scripts/dev_server.mjs` et tests d'intégration API/MCP validés.

---

## 2. Prochaines étapes (Mise en ligne)
1. Commiter et pousser la branche sur `main` (`kervoaz/recette-myriam`).
2. Importer le dépôt `kervoaz/recette-myriam` sur **Vercel** et définir 3 variables d'environnement :
   - `GEMINI_API_KEY` (Google AI Studio)
   - `GITHUB_TOKEN` (Fine-grained PAT sur `kervoaz/recette-myriam` avec *Contents: Read and write*)
   - `EDIT_PIN` (code secret pour Myriam)
3. Ouvrir l'URL Vercel sur le téléphone de Myriam → *Ajouter à l'écran d'accueil* → saisir le code PIN une fois.
