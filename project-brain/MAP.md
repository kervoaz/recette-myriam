# MAP — Cartographie du Dépôt `recette-myriam`

## 1. Dépôt & Emplacements
- **Dépôt Git principal** : `C:\Users\zou\dev\ZOU\recette-myriam`
- **Photos originales brutes** (non suivies dans le worktree, 39 `.jpg`, ~3 Mo chacune) : `C:\Users\zou\dev\ZOU\recette-myriam\Photos-1-001\`
- **Worktree actif** : `C:\Users\zou\orca\workspaces\recette-myriam\recette-myriam` (branche `christophe.kervoazou/recette-myriam`)

---

## 2. Arborescence du projet

| Chemin | Rôle |
| :--- | :--- |
| `site/index.html` | Site web statique autonome (données embarquées inline, recherche + filtres + visionneuse photo) |
| `site/images/page-01.jpg` … `page-39.jpg` | Copies redressées et optimisées web (max 1600 px, qualité 82) des 39 photos originales |
| `data/pages.json` | Métadonnées des 39 pages (correspondance `page-XX.jpg` ↔ nom de fichier original, dimensions, EXIF) |
| `data/batch_01.json` … `batch_05.json` | Transcriptions brutes par lot (lots de 7 à 8 pages) issues de la passe OCR |
| `data/recipes.json` | **Source de vérité** : les 43 recettes fusionnées, nettoyées, catégorisées et taguées |
| `data/mealie-export.json` | Export JSON-LD `schema.org/Recipe` prêt pour import ultérieur dans Mealie |
| `a-verifier.md` | Liste de révision à cocher pour Myriam (15 incomplètes, 22 à vérifier, 6 complètes) |
| `scripts/consolidate.py` | Fusionne `batch_01..05.json` + gère les recettes multi-pages → génère `recipes.json`, `mealie-export.json` et `a-verifier.md` |
| `scripts/build_site.py` | Injecte `data/recipes.json` dans le template HTML → génère `site/index.html` |
| `project-brain/` | Cerveau projet (vision, décisions, statut, notes d'analyse, handoff) |

---

## 3. Flux de données

```text
Photos-1-001/*.jpg (39 brutes)
   │  redressage EXIF + correction ori=3 + resize 1600px
   ▼
site/images/page-01..39.jpg  +  data/pages.json
   │  OCR vision en 5 lots parallèles
   ▼
data/batch_01..05.json
   │  python scripts/consolidate.py
   ▼
data/recipes.json  ──┬──► data/mealie-export.json
                     ├──► a-verifier.md
                     └──► python scripts/build_site.py ──► site/index.html
```
