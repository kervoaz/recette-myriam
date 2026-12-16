# CURRENT HANDOFF — Session du 2026-12-16

## 1. Accompli dans cette session
- **Cadrage** : Analyse comparative Mealie (sur Proxmox) vs première passe OCR + HTML statique. Validé que Mealie seul ne gère pas les multi-pages, pages multi-recettes et recettes incomplètes sans hallucinations.
- **Préparation des images** :
  - Localisé les 39 photos brutes dans `C:\Users\zou\dev\ZOU\recette-myriam\Photos-1-001\`.
  - Redressé les 39 images (EXIF + correction +90° CCW pour les 9 photos `ori=3`) et optimisé en JPEG 1600 px max dans `site/images/page-01.jpg` à `page-39.jpg` (`data/pages.json`).
- **OCR & Analyse complète** :
  - Traité les 39 pages en 5 lots parallèles (`data/batch_01.json` à `batch_05.json`), toutes les images vérifiées à l'endroit.
- **Consolidation & Génération** :
  - Écrit `scripts/consolidate.py` : fusion des 3 recettes multi-pages (p. 8–10, p. 22–23, p. 28–29), normalisation des 43 recettes dans `data/recipes.json`, export `data/mealie-export.json` (`schema.org/Recipe`) et rapport `a-verifier.md`.
  - Écrit `scripts/build_site.py` et généré `site/index.html` (autonome, recherche sans accents, filtres catégorie/statut/appareil, checklist ingrédients, impression, visionneuse photo manuscrite zoomable).
- **Cerveau projet** : Initialisé `project-brain/` (`AGENTS.md`, `PROJECT.md`, `MAP.md`, `STATUS.md`, `DECISIONS.md`, `notes.md`, `SESSIONS/CURRENT_HANDOFF.md`).

---

## 2. En cours / Non encore fait
- **Commit Git** : Tous les fichiers générés sont encore non commités dans le worktree (`christophe.kervoazou/recette-myriam`).
- **Relecture avec Myriam** : Aucune recette n'a encore été complétée/corrigée par Myriam (15 incomplètes, 22 à vérifier).
- **Déploiement** : Non encore hébergé (ouvert localement pour l'instant ; option LXC nginx sur Proxmox ou import Mealie à décider).

---

## 3. Prochaines étapes recommandées
1. Ouvrir `site/index.html` pour valider le rendu et parcourir `a-verifier.md` avec Myriam.
2. Si certaines pages avaient un verso non photographié (notamment le *Tajine de poulet aux amandes* p. 4 ou la dernière ligne du *Cheese cake Nutella* p. 39), prendre les photos manquantes.
3. Intégrer les réponses de Myriam dans `data/recipes.json`, régénérer `site/index.html` avec `python scripts/build_site.py`, puis commiter.
4. Déployer `site/` sur Proxmox (LXC nginx) et/ou importer `data/mealie-export.json` dans Mealie selon l'usage souhaité au quotidien.
