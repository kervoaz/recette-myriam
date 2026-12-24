# CURRENT HANDOFF : Session du 2026-12-24 (essai vocal fluide Gemini Live — `ADR-014`)

- **Bilan du 1er essai vocal (`docs/essai-ecoute.html`)** : 3 défauts relevés sur la tablette Lenovo : **bips Android** à la relance du micro, **limitation aux commandes fixes** (impossible de poser de vraies questions) et **voix robotique**.
- **Piste wrapper `agy` écartée (`ADR-014`)** : `agy` CLI est 100 % texte, ajoute 5 à 8 s de latence de harnais agent par tour, et présente une fragilité OAuth/CGU (tandis que le SDK Python `google-antigravity` requiert une `GEMINI_API_KEY`).
- **Crédits Google AI Pro confirmés** : l'utilisateur dispose bien des **10 $/mois de crédits API** inclus dans son abonnement Pro.
- **Prototype Gemini Live WebRTC construit (`ADR-014`)** :
  - `api/live-token.js` (+ route locale dans `scripts/dev_server.mjs`) : authentification `EDIT_PIN`, création d'interaction `gemini-live-1` (`fr-FR`, 6 voix studio au choix, 5 outils cuisine + `google_search`) et émission d'un jeton éphémère `auth_tokens/...` + relais SDP de secours.
  - `docs/essai-live.html` : flux audio WebRTC natif (`getUserMedia` sans bip Android, annulation d'écho, interruption *barge-in*), recettes réelles du carnet, cochage d'ingrédients/étapes et minuteurs pilotés à la voix, veille automatique après 3 min de silence (0 crédit consommé pendant les cuissons) et bouton « Copier le bilan ».
  - Tests automatisés Node + audit UI `impeccable detect --json docs/essai-live.html` validés.
- **Prochaines étapes** : publier sur Vercel (si validé par l'utilisateur) et tester `/essai-live.html` sur la tablette Lenovo (voix préférée, absence de bip, réactivité en cuisine), puis intégrer le mode vocal directement aux fiches du carnet.

---

# Session du 2026-12-24 (assistant de cuisine)

- **Mealie abandonné** et retiré de Home Assistant (`ADR-011`).
- **Piste du mode cuisine vocal** (`ADR-012`) : page `docs/essai-ecoute.html` publiée et essayée sur la tablette Lenovo. Elle fonctionne, mais reste à améliorer.
- **Piste de l'assistant élargi** (`ADR-013`) : évolution de l'assistant du carnet, avec les crédits API de l'abonnement Google AI Pro. Trois réponses attendues de l'utilisateur (titulaire, stockage, confirmation).
- **Prochaines étapes** : obtenir les défauts constatés (bouton « Copier le résultat » de la page), les corriger, puis intégrer le bouton « Cuisiner » dans `scripts/build_site.py`. Choisir ensuite la solution de liste de courses.

---

# Session du 2026-12-24 : recettes en cours en parallèle (`ADR-010`)

- Barre « En cuisine » persistante (onglets par recette, progression « Étape n/N », bouton `+`), swipe et flèches ← → entre fiches, étapes cochables avec surlignage de l'étape suivante, bouton « Terminé » avec annulation, progression mémorisée en `localStorage`.
- Code : `scripts/build_site.py` (CSS + HTML + JS) ; régénéré `docs/index.html` ; cache SW passé en `v4` (`docs/sw.js`).
- Vérifié en headless (Chromium, mobile 390 px + ordinateur 1280 px) : ouverture, `+` puis recherche, swipe, restauration des cases cochées, Terminé/Annuler, persistance après rechargement, aucune erreur JS.
- Repéré mais hors périmètre : avec le thème sombre actuel, l'encadré « Points à vérifier » (fond clair + texte forcé en blanc par le CSS perso) est illisible.
- Recherche sur mobile : le champ est maintenant dans un `<form>` (`enterkeyhint="search"`). Valider referme le clavier et défile jusqu'aux résultats (repoussés sous l'écran par les filtres) ; défiler au doigt referme aussi le clavier. Vérifié en headless mobile, reste à confirmer sur un vrai Android.
- Recherche : les accents étaient déjà ignorés (`norm()`), mais l'apostrophe typographique des claviers de téléphone (« d’amande ») ne donnait aucun résultat. `norm()` unifie maintenant les apostrophes, côté site et côté assistant (`api/_lib/tools.js`). Pas de recherche floue, volontairement (faux positifs).
- Suite : test terrain par Myriam sur téléphone.

---

# Session du 2026-12-17 : complétion des recettes incomplètes

- Les 20 recettes `incomplete` ont été complétées (étapes, quantités manquantes, temps, cuissons) et passées en `complete`, à la demande de l'utilisateur (exception à ADR-004, voir `ADR-009`). Note de traçabilité ajoutée sur chaque fiche.
- Régénération : `python scripts/sync_exports.py` puis `python scripts/build_site.py`.
- Vérification web des 20 recettes : 12 conformes, 8 avec écarts consignés en notes « Vérification web (17/12/2026) » avec sources (r-44, r-47, r-104, r-121, r-122, r-123, r-124, r-125). Les écarts touchent surtout les quantités manuscrites (cacao, sel, levure, eau) ; aucune étape modifiée.
- Suite : faire relire ces 20 fiches par Myriam (elle peut corriger via l'assistant).

---

# CURRENT HANDOFF — Session du 2026-12-16 (Passe 4 : Import de recettes par Photo & Lien URL texte / image / vidéo)

## 1. Accompli dans cette session
- **Extracteur multimodal d'URL (`api/_lib/url_importer.js`, `ADR-008`)** :
  - Protection anti-SSRF complète (validation protocole, DNS, blocage IP privées/locales/cloud metadata, suivi limité de redirections).
  - **Texte / Pages web / PDF** : extraction `schema.org/Recipe` (JSON-LD avec conversion des durées ISO 8601 en français), balises OpenGraph, nettoyage du texte HTML lisible, lecture native des fiches PDF, récupération de l'image principale pour lecture Vision (ex. infographies Pinterest) et fallback automatique via `url_context` Gemini si le site bloque le fetch direct.
  - **Images en ligne** : analyse Vision directe + sauvegarde dans `docs/images/` si le poids est léger (≤ 850 Ko).
  - **Vidéos en ligne** : analyse vidéo + audio native de Gemini sur **YouTube & Shorts** (`fileData`) enrichie du titre et de la description complète (`oEmbed` + `shortDescription`) ; `inline_data` ou Gemini Files API resumable upload pour les vidéos directes (`.mp4`/`.webm`/`.mov`) ; extraction `oEmbed` / légende / stickers / flux publics pour **TikTok** et **Instagram Reels**, avec message clair sans jargon si un post privé requiert une connexion.
  - Politique stricte **Zéro invention (`ADR-004`)** conservée sur tous les imports.
- **Outils & Backend (`api/_lib/tools.js`, `api/chat.js`, `api/mcp.js`)** :
  - Ajout du 10e outil `extract_recipe_from_url` (exposé au chat et à `/api/mcp`).
  - Support de **1 à 4 photos simultanées** (`body.images`, rétrocompatible `body.image`) pour photographier une recette sur plusieurs pages (recto/verso, livre, captures d'écran).
  - Normalisation automatique des catégories existantes et stockage de `source_url`, `source_type` et `source_title` sur les recettes (+ export `orgURL` / `isBasedOn` dans `scripts/sync_exports.py`).
- **Interface PWA (`scripts/build_site.py`, `docs/index.html`, `docs/manifest.webmanifest`, `docs/sw.js`)** :
  - Bouton **« Ajouter une recette »** dans l'en-tête principal + tiroir d'import rapide (photos multiples avec bouton `+ Page`, champ de collage de lien URL) dans l'assistant.
  - Déclaration `share_target` dans `manifest.webmanifest` permettant de partager directement un lien ou une vidéo depuis le téléphone vers *Recettes Myriam*.
  - Affichage du bouton **Voir la vidéo / l'image / la recette d'origine** et distinction *Fiche manuscrite originale* vs *Photo(s) de la recette* sur la fiche détail.
- **Actions importantes & vérifications** :
  - Régénération complète des artefacts via `python scripts/sync_exports.py` et `python scripts/build_site.py` (`docs/index.html`, `docs/manifest.webmanifest`) + incrément du cache Service Worker (`docs/sw.js` → `v3`).
  - Tests automatisés Node passés (protection anti-SSRF, durées ISO 8601, IDs YouTube/Shorts, parsing JSON-LD `schema.org/Recipe`, attachement multi-photos, normalisation de catégories et outil MCP `extract_recipe_from_url`).
  - Audit qualité UI (`impeccable detect --json docs/index.html`) passé avec **0 anomalie**.
  - Règle permanente ajoutée dans `project-brain/AGENTS.md` : consigner systématiquement les décisions, choix et actions importantes dans `project-brain/`.
  - Commit et push de l'ensemble sur `origin/main` (`kervoaz/recette-myriam`).

---

## 2. Prochaines étapes
1. Vérifier le déploiement Vercel automatique suite au push sur `main`.
2. Tester depuis le téléphone de Myriam (bouton *Ajouter une recette*, photos multiples, collage d'un lien texte/image/vidéo ou menu *Partager → Recettes Myriam*).
