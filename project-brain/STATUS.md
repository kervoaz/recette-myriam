# STATUS — État d'Avancement & Priorités

> Document court (max ~80 lignes), mis à jour en fin de session.

---

## 📌 Phase Actuelle
**Jalon actuel** : Passe 1 terminée (OCR, analyse, consolidation et génération du site statique). En attente de relecture/complétion avec Myriam.  
**Date de dernière mise à jour** : 2026-12-16

---

## 🎯 Priorités Immédiates
1. [x] Redresser et optimiser les 39 photos manuscrites dans `site/images/`.
2. [x] Transcrire et analyser les 39 pages → 43 recettes consolidées dans `data/recipes.json`.
3. [x] Générer le rapport `a-verifier.md`, le site statique `site/index.html` et l'export `data/mealie-export.json`.
4. [ ] **Relecture avec Myriam** à partir de `a-verifier.md` (15 recettes incomplètes + 22 à vérifier) pour compléter les étapes/quantités manquantes.
5. [ ] Appliquer les corrections dans `data/recipes.json` puis relancer `python scripts/build_site.py`.
6. [ ] Décider de l'hébergement final : dossier statique sur Proxmox (LXC nginx) et/ou import dans Mealie.

---

## 📊 État du corpus (43 recettes / 39 pages)
- 🟢 **Complètes** : 6
- 🟠 **À vérifier** : 22
- 🔴 **Incomplètes** : 15

---

## 🚧 Points d'attention
- Les modifications actuelles ne sont pas encore commitées sur la branche `christophe.kervoazou/recette-myriam`.
- Les 39 photos originales sont dans `C:\Users\zou\dev\ZOU\recette-myriam\Photos-1-001` (hors worktree) ; seules les copies optimisées sont dans `site/images/`.
