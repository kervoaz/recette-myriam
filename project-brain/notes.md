# Notes d'Analyse — Carnet de Recettes de Myriam

## 1. Synthèse quantitative
- **Source** : 39 photos `.jpg` dans `C:\Users\zou\dev\ZOU\recette-myriam\Photos-1-001\` (prises le 16/12/2026).
- **Résultat** : **43 recettes distinctes** après découpage des pages multi-recettes et fusion des recettes multi-pages.
- **Répartition par statut** :
  - 🟢 Complètes : **6**
  - 🟠 À vérifier : **22**
  - 🔴 Incomplètes : **15**
- **Répartition par catégorie** :
  - Gâteaux & Pâtisseries : 12
  - Biscuits & Goûters : 10
  - Plats salés : 7
  - Pâtes, Brioches & Pains : 5
  - Crèmes, Glaces & Desserts : 4
  - Entrées, Quiches & Tartes salées : 2
  - Boissons : 1
  - Sauces, Confitures & Bases : 1
  - Autre : 1 (*Recette pâte à modeler*, p. 34 — loisir créatif, non comestible)

---

## 2. Particularités structurelles traitées

### Recettes multi-pages fusionnées automatiquement (`scripts/consolidate.py`)
1. **Macarons pistache chocolat ivoire cannelle** : pages `08` (ingrédients) + `09` (étapes coques) + `10` haut (étapes ganache ivoire).
2. **Manti** : pages `22` (pâte, farce, façonnage et 1re cuisson) + `23` (préparation du bouillon et 2e cuisson).
3. **Tarte au Citron** (fiche imprimée Zôdio) : pages `28` (recto ingrédients) + `29` (verso étapes pâte sucrée, crème citron, meringue française).

### Pages contenant plusieurs recettes (découpées)
- **Page 01** : *Rochers coco* + *Glace fraise Thermomix*
- **Page 10** : *Ganache ivoire* (rattachée aux macarons p. 8–9) + *Tarama*
- **Page 14** : *Flan aux œufs* + *Flan lait de coco*
- **Page 26** : *Crevettes sauté à l'ail* + *Cookies NY*
- **Page 36** : **5 recettes** (listes d'ingrédients type machine à pain) : *Pain au citron et graine de pavot (1 kg)*, *Gâteau au cacao*, *Pâte à Pizza*, *Fougasse*, *Pâte à pâtes*.

### Doublons / Variantes croisés dans les notes
- **Cheese cake Nutella** : version liste d'ingrédients seule en **p. 33** vs version quasi complète en **p. 39** (dernière ligne coupée par le cadrage).
- **Biscuits amandes / noix de coco** : *Biscuit aux amandes (variante noix de coco)* en **p. 7** vs *Recettes biscuit noix de coco* en **p. 30** (tous deux au KitchenAid + presse-biscuits).

---

## 3. Exemples d'anomalies typiques repérées
- **Erreurs probables de recopie** :
  - *Glace fraise Thermomix* (p. 1) : « 50 à 60 mn » au lieu de secondes probables.
  - *Pasteis de nata* (p. 11) : « 250 gr de sucre » + « 125 g de sucre » dans le sirop (probablement 125 g d'eau).
  - *Muesli Maison* (p. 17) : « 14°C » au lieu de 140°C pour la variante barres.
- **Pages coupées ou interrompues** :
  - *[Gâteau au chocolat]* (p. 3) : titre coupé en haut, pas de sucre dans les ingrédients.
  - *Tajine de poulet aux amandes* (p. 4) : phrase coupée « Ajoutez les » en bas de page (suite absente de la p. 5 — peut-être au verso non photographié ?).
  - *Cheese cake Nutella* (p. 39) : toute dernière ligne coupée par le cadrage.
  - *Navettes* (p. 35) : fin de ligne légèrement tronquée (« pendt 10 »).
- **Recettes sans étapes (listes d'ingrédients uniquement)** :
  - *Crevettes sauté à l'ail* (p. 26), *Cheese Cake au Spéculos* (p. 27), *Donuts au four* (p. 31), *Cheese cake nutella* (p. 33), et les 5 recettes de la **p. 36**.
- **Recettes interrompues avant la cuisson** :
  - *Oreillettes* (p. 2) : s'arrête au repos de 2 h (pas de façonnage/friture).
  - *Meringue* (p. 21) : s'arrête au sirop à 117°C.

---

## 4. Workflow de mise à jour (post-relecture)
1. Parcourir `a-verifier.md` avec Myriam (ou ouvrir `site/index.html` filtré sur *Incomplètes* / *À vérifier* pour voir la photo en grand à côté).
2. Mettre à jour les recettes corrigées dans `data/recipes.json` (passer `status` à `"complete"` et vider `issues` au fur et à mesure).
3. Régénérer le site statique :
   ```powershell
   python scripts/build_site.py
   ```
4. Optionnel : si besoin d'actualiser `data/mealie-export.json` et `a-verifier.md` depuis `recipes.json` après édition directe, prévoir un petit script ou exporter directement depuis `recipes.json`.
