# PROJECT — Carnet de Recettes de Myriam

## 1. Vision & Objectif
Numériser le carnet de recettes manuscrites de Myriam (39 pages photographiées) pour en faire une base **propre, fiable, catégorisée et facilement recherchable**, consultable sur ordinateur ou téléphone, tout en conservant l'accès direct aux photos manuscrites originales.

## 2. Objectifs clés
1. **OCR fidèle** des 39 pages manuscrites (y compris pages multi-recettes et recettes sur plusieurs pages).
2. **Audit de complétude** : repérer explicitement les recettes incomplètes, les ratures, les titres absents et les erreurs de recopie probables sans rien inventer silencieusement.
3. **Consultation simple et rapide** : site HTML statique autonome (recherche instantanée sans accents, filtres par catégorie / statut / appareil, checklist d'ingrédients, affichage de la photo originale zoomable).
4. **Réversibilité vers Mealie (Proxmox)** : conserver un export structuré JSON-LD (`schema.org/Recipe`) prêt à être importé dans Mealie si le besoin d'édition mobile / listes de courses / planning de repas apparaît plus tard.

## 3. Stack technique
- **Traitement d'images & génération** : Python 3 + Pillow (`PIL`).
- **Source de vérité des données** : JSON structuré (`data/recipes.json`).
- **Rendu** : HTML / CSS / JS statique pur, zéro dépendance externe, compatible `file://` et hébergement léger (LXC nginx sur Proxmox ou GitHub Pages).
- **Export interopérable** : `data/mealie-export.json` (`schema.org/Recipe`).

## 4. Non-objectifs (à ce stade)
- Pas de base de données ni de backend serveur requis pour la consultation.
- Pas d'édition en ligne dans le site statique (les corrections se font dans `data/recipes.json` puis `python scripts/build_site.py`).
- Pas d'invention automatique d'étapes ou de quantités manquantes sans validation de Myriam.
