# STATUS — État d'Avancement & Priorités

> Document court (max ~80 lignes), mis à jour en fin de session.

---

## 📌 Phase Actuelle
**Jalon actuel** : Passe 4 terminée — La PWA **Carnet de Recettes de Myriam** permet désormais d'**ajouter des recettes depuis 1 à 4 photos ou depuis un lien URL (page web/texte, image, PDF ou vidéo YouTube / Shorts / TikTok / Instagram)** ainsi que via le menu **Partager** du téléphone (`ADR-008`).  
**Date de dernière mise à jour** : 2026-12-24

---

## 🎯 Priorités Immédiates
1. [x] Redresser, renuméroter et optimiser les 115 photos manuscrites dans `docs/images/page-NNN.jpg` (`ADR-006`).
2. [x] Transcrire et analyser les 115 pages → 128 recettes consolidées dans `data/recipes.json`.
3. [x] **Architecture PWA + Assistant Gemini (`ADR-007`)** :
   - Config dynamique du site (`data/site-config.json`), manifeste PWA (`docs/manifest.webmanifest`), icônes (`docs/icons/`) et Service Worker hors-ligne (`docs/sw.js`).
   - Backend serverless Vercel (`api/state.js`, `api/chat.js`, `api/mcp.js`) avec commits atomiques GitHub et bouton d'annulation en 1 clic.
4. [x] **Import multimodal Photo & Lien URL (`ADR-008`)** :
   - Extracteur sécurisé `api/_lib/url_importer.js` + outil `extract_recipe_from_url` (sites/blogs `schema.org/Recipe` + texte + fallback `url_context`, images, PDF, vidéos YouTube/TikTok/Instagram/MP4).
   - Envoi multi-photos (jusqu'à 4 pages), bouton **Ajouter une recette** en en-tête, `share_target` PWA et lien cliquable vers la source d'origine sur les fiches.
5. [x] **Publication sur `origin/main`** : commit et push sur `kervoaz/recette-myriam` (déclenche le déploiement automatique Vercel).
6. [x] **Recettes en cours en parallèle (`ADR-010`)** : barre « En cuisine », swipe entre fiches, étapes cochables, progression mémorisée.
7. [ ] **Test terrain & relecture autonome par Myriam** sur son téléphone (bouton *Ajouter une recette*, photos multiples, liens texte/image/vidéo et menu *Partager → Recettes Myriam*).
8. [x] **Mode cuisine & recherche vocale fluide (`ADR-014`)** : essai validé sur la tablette Lenovo, intégré directement dans le carnet (bouton « Parler » en en-tête, micro dans la recherche, bouton « Cuisiner en vocal » sur chaque fiche, barre vocale flottante avec minuteurs et veille auto 3 min à 0 crédit, pages d'essai supprimées, SW `v5`).
9. [ ] **Liste de courses (`ADR-015`)** : service séparé `../liste-courses` en ligne (https://liste-courses-omega.vercel.app), carnet raccordé. Reste l'essai réel : chat, voix et téléphones du foyer.
10. [ ] **Assistant élargi (`ADR-013`, piste)** : menus et questions générales, payé par les 10 $/mois de crédits API Google AI Pro (confirmés). La partie courses est traitée par `ADR-015`.
11. [ ] **Bug à corriger** : la recherche vocale avec une catégorie appelle `renderCategories()`, qui n'existe pas dans `scripts/build_site.py` (sans doute `initFilters()`).

---

## 📊 État du corpus (129 recettes / 115 pages)
- 🟢 **Complètes** : 59 (dont 20 complétées le 2026-12-17, `ADR-009`)
- 🟠 **À vérifier** : 70
- 🔴 **Incomplètes** : 0
