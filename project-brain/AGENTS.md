# Directives Agent IA — Project Brain (`recette-myriam`)

Ce dossier contient la mémoire structurée du projet **Carnet de Recettes de Myriam**.

---

## 1. Structure du Brain

- `PROJECT.md` : Vision du projet, objectifs, stack technique et non-objectifs.
- `MAP.md` : Cartographie du dépôt, des scripts, des données et des artefacts générés.
- `STATUS.md` : État d'avancement actuel et priorités immédiates (court, ~50-80 lignes max).
- `DECISIONS.md` : Registre des choix d'architecture et de démarche (ADR).
- `notes.md` : Analyse détaillée du corpus manuscrit, anomalies repérées et règles métier.
- `SESSIONS/CURRENT_HANDOFF.md` : Passage de relais de la dernière session.

---

## 2. Protocole de Session IA

### Début de session
Lire dans l'ordre :
1. `MAP.md`
2. `STATUS.md`
3. `SESSIONS/CURRENT_HANDOFF.md`

### En cours de session
- **Règle générale de traçabilité** : consigner systématiquement dans `project-brain/` toutes les **décisions**, **choix** et **actions importantes** :
  - Décisions structurantes et choix produit/techniques (avec alternatives rejetées) → `DECISIONS.md`.
  - Nouveaux fichiers, routes API ou flux majeurs → `MAP.md`.
  - Actions importantes réalisées (implémentations, tests, audits, builds, déploiements/pushs) → `SESSIONS/CURRENT_HANDOFF.md` et `STATUS.md`.
- Ne **jamais inventer** d'ingrédient, quantité ou étape manquante lors d'une mise à jour de recette : toute correction doit venir de Myriam ou d'une relecture vérifiée de la photo originale.
- Après modification de `data/recipes.json` ou `scripts/build_site.py`, toujours régénérer le site statique via `python scripts/build_site.py` (et `python scripts/sync_exports.py` si nécessaire).

### Commits
Règle immuable (demande de l'utilisateur, 2026-12-28) : tout commit fait depuis un poste, ici comme dans `liste-courses`, est signé `kervoaz`. À régler une fois dans chaque nouveau clone :

```
git config user.name kervoaz
git config user.email 5457410+kervoaz@users.noreply.github.com
```

### Fin de session
1. Mettre à jour `SESSIONS/CURRENT_HANDOFF.md`.
2. Mettre à jour `STATUS.md`.
