# Carnet de Recettes de Myriam

Application web progressive (**PWA**) du carnet de recettes manuscrites de Myriam (115 pages photographiées, 128 recettes), consultable hors-ligne en cuisine et **modifiable en totale autonomie simplement en discutant** (texte, dictée vocale ou photo) grâce à un assistant Gemini intégré.

## Déploiement sur Vercel (3 minutes)

1. Connecte-toi sur [vercel.com](https://vercel.com) avec ton compte GitHub et clique sur **Add New… → Project**.
2. Importe le dépôt **`kervoaz/recette-myriam`** (Vercel détecte automatiquement `vercel.json` avec `outputDirectory: "docs"`).
3. Dans **Environment Variables**, ajoute ces **3 variables** :
   - `GEMINI_API_KEY` : ta clé API Google AI Studio ([aistudio.google.com/apikey](https://aistudio.google.com/apikey)).
   - `GITHUB_TOKEN` : un *Fine-grained Personal Access Token* GitHub ([github.com/settings/personal-access-tokens/new](https://github.com/settings/personal-access-tokens/new)) limité au seul dépôt `kervoaz/recette-myriam` avec la permission **Repository permissions → Contents : Read and write**.
   - `EDIT_PIN` : le code secret de modification. Choisis 4 ou 5 mots au hasard, sans accent : il n'est saisi qu'une fois par appareil, et un code court se devine.
   *(Variables optionnelles : `GITHUB_OWNER=kervoaz`, `GITHUB_REPO=recette-myriam`, `GITHUB_BRANCH=main`, `GEMINI_MODEL=gemini-2.5-flash`.)*
4. Clique sur **Deploy**.
5. Dans **Firewall → Configure → New Rule**, limite les essais du code : *If* `Request Path` *Matches expression* `^/api/(chat|live-token|mcp)`, *Then* `Rate Limit`, fenêtre fixe de `600` secondes, `60` requêtes, clé `IP Address`, réponse `429`. Le serveur bloque déjà une adresse après 8 codes faux, mais son compteur repart à zéro avec chaque instance.

## Installation sur le téléphone de Myriam (30 secondes)

1. Ouvre l'URL Vercel (`https://recette-myriam.vercel.app` ou ton domaine) sur son téléphone :
   - **iPhone (Safari)** : bouton **Partager** → **Sur l'écran d'accueil**.
   - **Android (Chrome)** : menu **⋮** → **Installer l'application** (ou **Ajouter à l'écran d'accueil**).
2. Ouvre l'application, touche **Discuter & Modifier**, et saisis le `EDIT_PIN` **une seule fois** (il reste mémorisé sur son téléphone).

## Ce que Myriam peut demander à l'assistant

- **Compléter / corriger les recettes** : *« On passe en revue les recettes incomplètes ? »*, *« Sur la glace fraise, c'est 50 secondes et une brique de 20 cl, passe-la en complète »*.
- **Ajouter une recette depuis une ou plusieurs photos** : toucher **Ajouter une recette** (ou l'icône appareil photo) pour photographier une fiche manuscrite, les pages d'un livre/magazine (jusqu'à 4 pages d'un coup) ou envoyer une capture d'écran.
- **Importer depuis un lien URL (texte, image, PDF ou vidéo)** : coller un lien (site de cuisine type Marmiton/750g, blog, lien d'image, fiche PDF ou vidéo **YouTube / Shorts / TikTok / Instagram Reel**) — ou utiliser directement **Partager → Recettes Myriam** sur Android.
- **Personnaliser le site** : *« Mets le site en vert sauge »* (thèmes `terracotta`, `sauge`, `ardoise`, `prune`, `miel`, `chocolat` ou couleurs sur mesure), *« Agrandis l'écriture »*, *« Change le titre en… »*.
- **Annuler** : bouton **Annuler** en haut de la discussion (ou dire *« Annule ta dernière modification »*).

## Développement local

```powershell
$env:ALLOW_LOCAL_FS = "1"
$env:EDIT_PIN = "1234"
$env:GEMINI_API_KEY = "votre_cle_gemini"
npm run dev
```
