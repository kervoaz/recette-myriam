# STATUS — État d'Avancement & Priorités

> Document court (max ~80 lignes), mis à jour en fin de session.

---

## 📌 Phase Actuelle
**Jalon actuel** : Passe 3 terminée — Les **115 pages (128 recettes)** sont intégrées dans la nouvelle **PWA tout-en-un pour Vercel** avec assistant conversationnel **Gemini** intégré (`ADR-007`). Prêt à déployer sur Vercel et installer sur le téléphone de Myriam.  
**Date de dernière mise à jour** : 2026-12-16

---

## 🎯 Priorités Immédiates
1. [x] Redresser, renuméroter et optimiser les 115 photos manuscrites dans `docs/images/page-NNN.jpg` (`ADR-006`).
2. [x] Transcrire et analyser les 115 pages → 128 recettes consolidées dans `data/recipes.json`.
3. [x] **Architecture PWA + Assistant Gemini (`ADR-007`)** :
   - Config dynamique du site (`data/site-config.json`), manifeste PWA (`docs/manifest.webmanifest`), icônes (`docs/icons/`) et Service Worker hors-ligne (`docs/sw.js`).
   - Backend serverless Vercel (`api/state.js`, `api/chat.js`, `api/mcp.js`) avec commits atomiques GitHub et bouton d'annulation en 1 clic.
   - GitHub Action `.github/workflows/rebuild-site.yml` pour régénérer le site statique et les exports après chaque modification de Myriam.
4. [ ] **Déploiement Vercel (3 min)** : importer `kervoaz/recette-myriam` dans Vercel et configurer `GEMINI_API_KEY`, `GITHUB_TOKEN` et `EDIT_PIN`.
5. [ ] **Installation sur le téléphone de Myriam** : ajouter la PWA à l'écran d'accueil et saisir le code PIN une seule fois.
6. [ ] **Relecture autonome par Myriam** des 39 recettes incomplètes et 73 à vérifier directement en discutant avec l'assistant.

---

## 📊 État du corpus (128 recettes / 115 pages)
- 🟢 **Complètes** : 16
- 🟠 **À vérifier** : 73
- 🔴 **Incomplètes** : 39
