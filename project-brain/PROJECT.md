# PROJECT — Carnet de Recettes de Myriam

## 1. Vision & Objectif
Numériser le carnet de recettes manuscrites de Myriam (39 pages photographiées) pour en faire une base **propre, fiable, catégorisée et facilement recherchable**, consultable sur ordinateur ou téléphone, tout en conservant l'accès direct aux photos manuscrites originales.

## 2. Objectifs clés
1. **OCR fidèle** des 39 pages manuscrites (y compris pages multi-recettes et recettes sur plusieurs pages).
2. **Audit de complétude** : repérer explicitement les recettes incomplètes, les ratures, les titres absents et les erreurs de recopie probables sans rien inventer silencieusement.
3. **Consultation simple et rapide (PWA)** : application web installable sur téléphone/tablette/PC, fonctionnant aussi hors-ligne en cuisine (recherche instantanée sans accents, filtres par catégorie / statut / appareil, checklist d'ingrédients, photo originale zoomable).
4. **Autonomie totale pour Myriam par discussion** : assistant conversationnel Gemini intégré au site (texte, dictée vocale, envoi de photo de page manquante, code PIN mémorisé) lui permettant de compléter/corriger les recettes et de personnaliser l'apparence du site en langage naturel, avec mise à jour immédiate et annulation en 1 clic.
5. **Réversibilité** : conserver un export structuré JSON-LD (`schema.org/Recipe`), lisible par d'autres applications de recettes. Mealie n'est plus la cible (`ADR-011`) ; le fichier garde son nom `data/mealie-export.json`.

## 3. Stack technique
- **Traitement d'images & génération statique** : Python 3 + Pillow (`PIL`), `scripts/build_site.py`.
- **Source de vérité des données (100 % Git)** : `data/recipes.json` (recettes) et `data/site-config.json` (apparence & textes du site) dans `kervoaz/recette-myriam`.
- **Frontend PWA** : HTML / CSS / JS statique pur dans `docs/` (`index.html`, `manifest.webmanifest`, `sw.js`), zéro framework lourd, compatible Vercel, GitHub Pages et hors-ligne.
- **Backend Serverless (Vercel `api/`)** : Node.js léger appelant l'API **Gemini (`gemini-2.5-flash`)** (Function Calling + Vision) et l'API GitHub Contents/Git Data (`api/state.js`, `api/chat.js`, `api/mcp.js`).
- **CI/CD** : Vercel (déploiement continu) + GitHub Actions (`.github/workflows/rebuild-site.yml` pour maintenir `docs/index.html`, `data/mealie-export.json` et `a-verifier.md` synchronisés à chaque commit).

## 4. Non-objectifs (à ce stade)
- Pas de base de données externe propriétaire : Git reste l'unique stockage persistant et l'historique d'annulation.
- Pas de formulaires d'administration complexes : tout passe par la discussion naturelle avec l'assistant.
- Pas d'invention automatique d'étapes ou de quantités manquantes sans validation explicite de Myriam (`ADR-004`).
