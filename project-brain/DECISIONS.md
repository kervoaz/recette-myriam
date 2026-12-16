# DECISIONS — Registre des Choix d'Architecture (ADR)

Journal séquentiel (append-only) des décisions prises sur le projet `recette-myriam`.

---

## [ADR-001] Première passe d'analyse IA en amont plutôt qu'import direct dans Mealie
- **Date** : 2026-12-16
- **Statut** : Accepté
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
Le carnet contient 39 photos manuscrites présentant des cas complexes : orientation tournée à 90°, plusieurs recettes sur une même page (jusqu'à 5 en p. 36), recettes étalées sur 2 à 3 pages (p. 8–10, p. 22–23, p. 28–29), recettes sans titre (p. 3), ratures, encre qui traverse du verso et recettes incomplètes.

### 2. Décision Prise
Réaliser une première passe d'OCR + audit structuré en lot (5 lots parallèles de 7–8 pages) vers un jeu de données JSON versionnable (`data/recipes.json`) accompagné d'un rapport d'anomalies (`a-verifier.md`).

### 3. Alternatives Rejetées
- **Import image natif de Mealie (OpenAI/Ollama)** : Rejeté en première passe car pensé pour du 1 photo = 1 recette, ne gère pas les multi-pages ni les pages multi-recettes, et risque d'halluciner silencieusement les quantités/étapes manquantes sans produire de liste de vérification.
- **OCR classique (Tesseract / PaddleOCR)** : Rejeté car nettement moins fiable sur l'écriture manuscrite cursive avec ratures, surcharges et encre traversante.

### 4. Conséquences & Impacts
- Permet une relecture ciblée avec Myriam sans devoir rouvrir les 39 photos.
- Données propres, pérennes et indépendantes de tout outil.

---

## [ADR-002] Rendu en site HTML statique autonome + export JSON-LD pour Mealie
- **Date** : 2026-12-16
- **Statut** : Accepté
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
Besoin d'un rendu consultable immédiatement (PC/téléphone ou petit LXC nginx sur Proxmox) avec recherche rapide, filtrage par catégorie et accès direct à la photo manuscrite d'origine, sans bloquer une migration future vers Mealie.

### 2. Décision Prise
Générer un fichier `site/index.html` autonome (données JSON embarquées inline pour fonctionner aussi en `file://` sans serveur HTTP) via `scripts/build_site.py`, et produire en parallèle `data/mealie-export.json` au format standard `schema.org/Recipe`.

### 3. Alternatives Rejetées
- **Déploiement Mealie immédiat comme unique interface** : Rejeté pour la phase 1 (maintenance conteneur/BDD inutile tant que les recettes ne sont pas validées, et moins souple pour afficher la photo manuscrite multi-pages côte à côte).
- **Fetch dynamique de `recipes.json` côté navigateur** : Rejeté car bloqué par CORS lors d'une ouverture locale en `file://`.

### 4. Conséquences & Impacts
- Zéro maintenance, ouverture instantanée hors-ligne ou sur nginx Proxmox.
- Régénération en < 1 seconde après chaque modification de `data/recipes.json`.
- Import en masse dans Mealie possible à tout moment via `data/mealie-export.json`.

---

## [ADR-003] Redressage EXIF + correction manuelle des 9 photos `ori=3`
- **Date** : 2026-12-16
- **Statut** : Accepté
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
Les 39 photos brutes (4000×3000, ~3 Mo) avaient deux tags EXIF d'orientation : `6` (30 photos) et `3` (9 photos : pages 07–14 et 16). Après `PIL.ImageOps.exif_transpose()`, les 30 photos `ori=6` étaient droites mais les 9 photos `ori=3` restaient tournées à 90° sens horaire.

### 2. Décision Prise
Appliquer `exif_transpose()` sur toutes les images, puis une rotation supplémentaire de +90° anti-horaire (`rotate(90, expand=True)`) sur les 9 pages `ori=3`, et redimensionner à 1600 px max (JPEG qualité 82) dans `site/images/`.

### 3. Alternatives Rejetées
- **Laisser les photos brutes de 3 Mo** : Rejeté car inutilement lourd pour le web mobile (~115 Mo au total) et mal orienté dans certains visualiseurs ignorant l'EXIF.

### 4. Conséquences & Impacts
- Toutes les 39 pages vérifiées visuellement à l'endroit (`orientation_ok: true`).
- Poids total web très léger tout en gardant le manuscrit parfaitement lisible au zoom.

---

## [ADR-004] Politique stricte de non-hallucination et typage de complétude
- **Date** : 2026-12-16
- **Statut** : Accepté
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
Plusieurs recettes sont incomplètes (listes d'ingrédients sans étapes, fin de page coupée) ou comportent des erreurs probables de recopie.

### 2. Décision Prise
Interdire toute invention d'ingrédient, de quantité ou d'étape lors de l'OCR. Chaque recette reçoit un `status` explicite (`complete`, `a_verifier`, `incomplete`) et une liste `issues` en français, reprise dans `a-verifier.md` et mise en évidence dans l'interface HTML.

### 3. Alternatives Rejetées
- **Compléter automatiquement avec des recettes "standard" via IA** : Rejeté car cela dénaturerait les recettes familiales de Myriam sans qu'on puisse distinguer l'original de l'ajout IA.

### 4. Conséquences & Impacts
- Confiance totale dans la fidélité au carnet original.
- Relecture rapide et ciblée avec Myriam.

---

## [ADR-005] Publication publique sur GitHub Pages (`kervoaz/recette-myriam`)
- **Date** : 2026-12-16
- **Statut** : Accepté
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
Rendre le carnet de recettes facilement accessible en ligne via une URL simple, avec déploiement automatique à chaque mise à jour de `site/`.

### 2. Décision Prise
Publier le dépôt sur le compte GitHub personnel `kervoaz` (`kervoaz/recette-myriam`) avec un workflow GitHub Actions (`.github/workflows/pages.yml`) déployant uniquement le dossier `site/` (~6,87 Mo) sur GitHub Pages (`https://kervoaz.github.io/recette-myriam/`). Les photos brutes (`Photos-1-001/`) restent exclues via `.gitignore`.

### 3. Alternatives Rejetées
- **Publication sur le compte pro `christophekervoazou-exfabrica`** : Rejetée car projet personnel/familial.
- **Hébergement Proxmox LXC nginx** : Gardé comme option secondaire si besoin d'un accès privé ultérieur, mais GitHub Pages est plus simple et sans maintenance pour un lien public.

### 4. Conséquences & Impacts
- URL publique permanente et HTTPS automatique.
- Chaque `git push` sur `main`/`master` met le site à jour automatiquement en ~20 secondes.


---

## [ADR-006] Renumérotation des pages dans l'ordre chronologique des photos
- **Date** : 2026-12-16
- **Statut** : Accepté
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
76 photos manquantes ont été ajoutées (115 au total), avec des horodatages intercalés entre les 39 premières. Garder les anciens numéros et ajouter les nouveaux à la suite aurait cassé l'ordre du classeur et la détection des recettes à cheval sur deux photos.

### 2. Décision Prise
Numéroter toutes les pages selon l'ordre des noms de fichiers (horodatage = ordre du classeur), sur 3 chiffres (`docs/images/page-NNN.jpg`). `scripts/prepare_images.py` renomme les images existantes, prépare les nouvelles (EXIF + corrections de `data/rotations.json`) et renumérote les `data/batch_*.json` ; la correspondance ancien/nouveau est dans `data/page_renumbering.json`. `scripts/consolidate.py` déduit désormais les fusions multi-pages du champ `continuation_of_previous` et les renvois entre doublons de `CROSS_REFS`.

### 3. Conséquences & Impacts
- Les numéros de page de la passe 1 ont changé (ex. ancienne p. 1 = p. 45).
- Ajouter d'autres photos plus tard : relancer `prepare_images.py`, transcrire les pages `"processed": false` dans un nouveau `batch_NN.json`, puis `consolidate.py` et `build_site.py`.
