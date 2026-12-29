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

---

## [ADR-007] Passage en PWA tout-en-un sur Vercel avec assistant conversationnel Gemini et source de vérité Git
- **Date** : 2026-12-16
- **Statut** : Accepté
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
Myriam souhaite pouvoir relire, compléter et ajuster ses recettes ainsi que l'apparence du site en totale autonomie, sans aucune connaissance informatique, simplement en discutant (texte, dictée vocale ou envoi de photo depuis son téléphone). L'option *Custom Apps (MCP)* n'étant pas encore activée sur son compte Gemini personnel grand public, une intégration uniquement via l'application mobile Gemini native n'est pas utilisable immédiatement.

### 2. Décision Prise
Transformer le carnet en **Progressive Web App (PWA) tout-en-un hébergée sur Vercel** :
- **Frontend (`docs/`)** : conservé en HTML/CSS/JS statique généré par `scripts/build_site.py` (reste 100 % compatible GitHub Pages et consultation hors-ligne via Service Worker `docs/sw.js` + `docs/manifest.webmanifest`), enrichi d'un panneau de discussion intégré (texte, dictée vocale, prise de photo) et d'une synchronisation temps réel via `GET /api/state`.
- **Personnalisation du site (`data/site-config.json`)** : fichier JSON versionné pilotant le titre, le sous-titre, le message d'accueil, le thème de couleurs (palettes prédéfinies ou couleurs personnalisées), l'échelle typographique et du CSS personnalisé additionnel.
- **Backend Serverless Vercel (`api/`)** :
  - `GET /api/state` : lit en direct la dernière version de `data/recipes.json` et `data/site-config.json` sur GitHub (`kervoaz/recette-myriam`) pour refléter toute modification en ~2 secondes sur l'écran de Myriam sans attendre la fin d'un redéploiement statique.
  - `POST /api/chat` : protégé par un code PIN (`EDIT_PIN` mémorisé sur l'appareil de Myriam), orchestre **Gemini (`gemini-2.5-flash`)** avec *Function Calling* (édition/ajout/suppression de recettes, ajout de photos de pages manquantes, personnalisation guidée ou CSS du site, et annulation du dernier changement `revert_last_change`) tout en respectant strictement `ADR-004` (zéro invention sans validation de Myriam). Chaque modification produit un **commit Git atomique** via l'API GitHub.
  - `POST /api/mcp` : expose ces mêmes outils en MCP *Streamable HTTP* pour anticiper une connexion future directe depuis l'application Gemini lorsque *Custom Apps* sera disponible sur son compte.
- **Automatisation GitHub (`.github/workflows/rebuild-site.yml`)** : régénère automatiquement `docs/index.html`, `data/mealie-export.json` et `a-verifier.md` à chaque commit touchant `data/` ou `scripts/`.

### 3. Alternatives Rejetées
- **MCP custom branché uniquement sur l'app mobile Gemini** : Rejeté à court terme car l'option *Custom Apps* n'est pas disponible sur le compte Google personnel de Myriam (gardé en bonus via `/api/mcp` pour plus tard).
- **GitHub Pages + Cloudflare Worker séparé** : Rejeté au profit de Vercel tout-en-un pour éviter de maintenir deux plateformes distinctes, gérer du CORS inter-domaines et subir 30–60 s de latence de cache GitHub Pages après chaque modification.
- **Base de données externe (Supabase / Firebase / KV)** : Rejetée afin de conserver 100 % des données versionnées, lisibles et réversibles en 1 clic dans le dépôt Git `kervoaz/recette-myriam`.

### 4. Conséquences & Impacts
- Autonomie totale pour Myriam depuis une icône d'application sur son téléphone (voix, texte, photo, bouton d'annulation).
- Mise à jour visuelle quasi instantanée (~2 s) côté interface + persistance Git propre et traçable.
- Coût d'infrastructure nul (Vercel Hobby + Google AI Studio + GitHub).

---

## [ADR-008] Import multimodal de recettes depuis photos multiples et liens URL (texte, image, PDF, vidéo)
- **Date** : 2026-12-16
- **Statut** : Accepté
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
Myriam souhaite pouvoir enrichir son carnet non seulement à partir de fiches manuscrites, mais aussi en photographiant une recette (livre, magazine, capture d'écran sur 1 à 4 pages) ou en collant/partageant un lien URL pointant vers une page web (site de cuisine, blog), une image/infographie, un PDF ou une vidéo (YouTube, Shorts, TikTok, Instagram Reel, vidéo directe).

### 2. Décision Prise
1. **Extracteur multimodal sans binaire natif (`api/_lib/url_importer.js`)** compatible Vercel Serverless :
   - Validation anti-SSRF stricte (DNS + blocage IP privées/locales/metadata, redirections contrôlées).
   - **Pages web / blogs** : extraction `schema.org/Recipe` (JSON-LD), balises OpenGraph, texte lisible nettoyé + image principale (pour lecture Vision si la recette est sur une infographie type Pinterest), avec repli automatique sur l'outil natif Gemini `url_context` si un site bloque le fetch HTTP direct.
   - **Images & PDF directs** : transmission binaire à Gemini Vision (`inline_data`), avec sauvegarde optionnelle de l'image dans `docs/images/` uniquement si son poids reste léger (≤ 850 Ko) pour préserver la taille du dépôt Git (`ADR-003`).
   - **Vidéos** : lecture vidéo + audio native par Gemini via `fileData` sur les URL YouTube / Shorts (combinée à la description écrite complète `oEmbed` + `shortDescription`), `inline_data` ou Gemini Files API resumable upload pour les flux vidéo directs, et extraction `oEmbed` / légende / stickers / flux publics pour TikTok et Instagram (avec consigne simple de capture d'écran si une publication privée exige une connexion).
   - Respect strict d'`ADR-004` (**Zéro invention**) : toute quantité ou étape non dite/écrite dans la vidéo ou le lien est signalée dans `issues` avec un statut `a_verifier` ou `incomplete`.
2. **Multi-photos & UX simplifiée (`docs/index.html`, `docs/manifest.webmanifest`)** :
   - Sélection jusqu'à 4 photos compressées côté client (1600 px JPEG) avec aperçu multi-vignettes (`+ Page`).
   - Bouton dédié **« Ajouter une recette »** en haut du site + tiroir rapide photo/lien dans l'assistant + `share_target` PWA permettant de partager un lien depuis n'importe quelle application mobile vers *Recettes Myriam*.
   - Conservation de `source_url`, `source_type` et `source_title` sur la fiche recette (bouton *Voir la vidéo / recette d'origine* et export `orgURL` / `isBasedOn` vers Mealie).

### 3. Alternatives Rejetées
- **`yt-dlp` / `ffmpeg` côté serveur** : Rejeté car non portable dans les fonctions serverless Node.js Vercel Hobby et fragile face aux blocages IP data-center.
- **Formulaire de saisie multi-champs séparé** : Rejeté conformément à `PROJECT.md` (zéro formulaire d'administration complexe, tout reste fluide et annulable en 1 clic via l'assistant).

---

## [ADR-009] Exception à ADR-004 : complétion des 20 recettes incomplètes
- **Date** : 2026-12-17
- **Statut** : Accepté
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
20 recettes restaient au statut `incomplete` (listes d'ingrédients sans étapes, fin de page coupée, recettes de machine à pain sans programme). La relecture des photos a confirmé qu'aucune page de suite n'existe : l'information manquante n'a jamais été écrite.

### 2. Décision Prise
À la demande explicite de l'utilisateur, les étapes, quantités manquantes, temps et cuissons ont été rédigés (pratiques culinaires courantes, cohérentes avec les ingrédients écrits) et les 20 recettes passent au statut `complete`. Le texte manuscrit d'origine est conservé tel quel quand il existait. Chaque recette complétée porte une note de traçabilité : « Étapes, temps et cuissons complétés le 17/12/2026 (absents de la fiche manuscrite) : à ajuster selon l'habitude de Myriam. »

### 3. Alternatives Rejetées
- **Suggestions marquées avec statut `a_verifier`** : écartée par l'utilisateur.
- **Attendre la dictée de Myriam recette par recette** : écartée par l'utilisateur.

### 4. Conséquences & Impacts
- ADR-004 reste la règle par défaut pour les imports et l'assistant Gemini ; cette exception ne concerne que ces 20 recettes.
- Myriam peut corriger toute étape via l'assistant (annulation en 1 clic).

---

## [ADR-010] Recettes en cours : barre « En cuisine » persistante + swipe entre fiches
- **Date** : 2026-12-24
- **Statut** : Accepté
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
Myriam réalise souvent plusieurs recettes en parallèle (typiquement un plat et un dessert). Après avoir ouvert une fiche puis lancé une autre recherche, il fallait tout rechercher à nouveau et la progression (ingrédients cochés) était perdue à chaque fermeture.

### 2. Décision Prise
- Toute fiche ouverte devient « en cours » (max 4, éviction de la moins récemment consultée, expiration après 12 h d'inactivité). État stocké en `localStorage` (`myriam_carnet_cooking_v1`) : ingrédients cochés, étapes faites, photo affichée, position de lecture. Progression remise à zéro si le nombre d'ingrédients ou d'étapes de la recette a changé.
- **Barre « En cuisine »** fixe en bas d'écran, visible sur la grille et sur la fiche : un onglet par recette (titre + « Étape 3/9 »), onglet actif en couleur d'accent, bouton `+` (sur la fiche) qui ferme la fiche et place le curseur dans la recherche.
- **Swipe horizontal** sur la fiche (et flèches ← → au clavier) pour passer d'une recette en cours à l'autre, avec animation de glissement ; astuce affichée une seule fois sur écran tactile.
- **Étapes cochables** (toucher une étape faite) : l'étape suivante est surlignée pour reprendre d'un coup d'œil.
- Bouton **Terminé** sur la fiche pour retirer une recette (bascule sur l'autre recette en cours), avec toast « Annuler ». Le même bouton est répété sous la dernière étape (« Recette terminée »), là où l'on se trouve en fin de cuisson. Le × ferme la fiche sans la retirer.
- Changer de recette utilise `history.replaceState` : le bouton retour referme la fiche au lieu de remonter tout l'historique des bascules.
- Styles des nouveaux éléments blindés (`!important`, sélecteurs à 2 classes) contre le CSS personnalisable du site, qui repeint tous les `button` et `li`.

### 3. Alternatives Rejetées
- **Onglets en haut de la fiche seulement** : invisibles depuis la grille, donc ne résolvent pas le retour après une nouvelle recherche.
- **Swipe seul** : non découvrable et inutilisable sur ordinateur ; gardé comme raccourci en plus des onglets.
- **Ajout explicite « Je cuisine cette recette »** : une étape de plus ; l'utilisateur a demandé qu'ouvrir une fiche suffise.
- **Écran partagé plat/dessert** : illisible sur téléphone.

### 4. Conséquences & Impacts
- Aucun changement backend ni de données ; tout est local à l'appareil.
- Consulter une fiche « pour voir » l'ajoute aussi aux recettes en cours (plafond de 4 et expiration 12 h pour limiter l'encombrement).

---

## [ADR-011] Abandon de Mealie : le carnet est la seule source des recettes
- **Date** : 2026-12-24
- **Statut** : Accepté (amende `ADR-002` sur la cible Mealie)
- **Dépôts impactés** : `recette-myriam`, `assistant-maison`, `infra-maison`

### 1. Contexte & Problème
Mealie avait été installé pour test dans Home Assistant et prévu comme destination possible des recettes. L'application ne convient pas à l'utilisateur, ce qui a motivé la création de ce carnet.

### 2. Décision Prise
Mealie est abandonné et retiré de Home Assistant. Le carnet est la seule source des recettes, sans copie ni synchronisation vers Mealie.

### 3. Alternatives Rejetées
- **Synchroniser le carnet vers Mealie** : deux copies à garder alignées, pour une application dont l'utilisateur ne veut pas.

### 4. Conséquences & Impacts
- L'export `data/mealie-export.json` est conservé comme format d'échange standard (`schema.org/Recipe`). Aucun changement de code.
- La liste de courses, portée jusque-là par Mealie, n'a plus de support : solution à choisir (dans le carnet, Bring! ou Home Assistant).

---

## [ADR-012] Mode cuisine vocal dans le carnet (piste à l'essai)
- **Date** : 2026-12-24
- **Statut** : Proposé. Premier essai concluant sur tablette, à améliorer avant intégration
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
Besoin : que la recette soit lue à voix haute et qu'on avance sans les mains (« suivant », « répète »), sur une ancienne tablette Lenovo Tab M10 FHD Plus (TB-X606F) dédiée à la cuisine.

### 2. Piste retenue
Tout faire dans le carnet, avec les fonctions vocales du navigateur (reconnaissance et synthèse vocales, maintien de l'écran allumé). Un bouton « Cuisiner » sur la fiche lancerait la lecture étape par étape. Pas de phrase d'écoute nécessaire : la page écoute en continu entre deux lectures, micro coupé pendant qu'elle parle.

Page d'essai temporaire : `docs/essai-ecoute.html` (recette d'exemple, non liée depuis le carnet).

**Résultat du premier essai (2026-12-24)** : « ça fonctionne, pas parfait pour l'instant, mais c'est une piste » (utilisateur). Les défauts précis et les mesures de la page n'ont pas été relevés.

### 3. Alternatives étudiées
- **Google Nest Hub** : écarté par l'utilisateur, pas personnalisable (seul « Ok Google » l'active, applications vocales tierces arrêtées par Google en 2023).
- **Home Assistant comme moteur du pas à pas** : plus de pièces pour le même résultat, et ne sert pas sur le téléphone de Myriam. Reste utile pour les courses, la musique et la maison (projet `assistant-maison`).
- **Flasher la tablette** : inutile, la phrase d'écoute dépend de l'application et non d'Android.
- **Replis si l'écoute continue gêne** : détection de mots embarquée dans la page, ou gros bouton « Parler ».

### 4. Conséquences & Points à surveiller
- Chrome peut envoyer le son du micro à Google pour la transcription ; connexion probablement nécessaire.
- À préciser : bips à chaque relance du micro, distance, bruit de hotte, déclenchements involontaires, qualité de la voix.
- Pour les recettes `a_verifier`, le signaler à voix haute avant de commencer.
- Supprimer `docs/essai-ecoute.html` une fois le mode cuisine intégré.

---

## [ADR-013] Assistant élargi dans le carnet, financé par l'abonnement Gemini (piste)
- **Date** : 2026-12-24
- **Statut** : Proposé. Rien n'est construit, points ouverts ci-dessous
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
L'utilisateur veut un assistant de plus haut niveau, capable d'utiliser le carnet, de gérer la liste de courses et de répondre à des questions générales, en s'appuyant sur son abonnement Google AI **Pro**.

### 2. Piste proposée
Faire évoluer l'assistant existant (`api/chat.js`, outils de `api/_lib/tools.js`) plutôt que d'en créer un autre. Ordre envisagé :
1. Liste de courses partagée dans le carnet, avec un petit stockage en ligne.
2. Rôle élargi : courses, menus, questions générales avec recherche Google.
3. Lien avec le mode cuisine vocal (`ADR-012`).

**Financement** : les abonnements Pro et Ultra donnent des crédits mensuels utilisables pour l'API Gemini ([annonce Google, 2026-11-13](https://blog.google/innovation-and-ai/technology/developers-tools/google-cloud-credits-gdp-ai-studio/)). Conditions : titulaire de l'abonnement seulement, profil Developer Program, facturation Cloud, prépaiement minimum de 5 $. Montant pour Pro : 10 $ par mois selon [un site tiers](https://enjoy.dev/blog/google-ai-pro-ultra-api-credits/), à confirmer sur le compte. Prévoir un plafond de dépense.

### 3. Alternatives étudiées
- **Carnet branché dans l'application Gemini** via `/api/mcp` : pas possible en France pour l'instant. Les applications personnalisées sont réservées aux [États-Unis, en anglais](https://support.google.com/gemini/answer/17209137?hl=en) (relevé le 2026-12-24). À revérifier plus tard.
- **Agent tiers (Hermes...) connecté avec le compte Gemini** : à éviter, des utilisateurs rapportent des suspensions d'accès.
- **Application Gemini + Google Keep** : utilisable dès maintenant pour la liste de courses et les questions générales, mais sans accès aux recettes. Solution d'attente.

### 4. Points ouverts
- L'abonnement est-il au nom de la personne qui réclamera les crédits ? La clé `GEMINI_API_KEY` actuelle devra dépendre du projet qui les reçoit. *(Confirmé le 2026-12-24 : les 10 $/mois de crédits Google AI Pro sont bien disponibles sur le compte.)*
- Accepter un stockage en ligne pour la seule liste de courses (exception à « tout dans Git », `ADR-007`) ?
- Modifier la liste sans confirmation, avec un bouton Annuler (conseillé) ?
- Vérifier que le modèle utilisé accepte ensemble la recherche Google et les outils du carnet.

---

## [ADR-014] Mode cuisine & recherche vocale fluide via Gemini Live API (WebRTC + bascule WebSocket) plutôt que Web Speech API ou wrapper `agy`
- **Date** : 2026-12-24
- **Statut** : Accepté et intégré dans le carnet (`scripts/build_site.py`, `api/live-token.js`)
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Retour du premier essai (`ADR-012`)
Le retour terrain de l'utilisateur sur `docs/essai-ecoute.html` (tablette Lenovo Tab M10 FHD Plus) a mis en évidence 3 défauts rédhibitoires des API vocales natives du navigateur (`webkitSpeechRecognition` + `speechSynthesis`) :
1. **Bips système Android** à chaque relance de `SpeechRecognition` ;
2. **Limitation des informations** (reconnaissance bornée à 4 mots-clés rigides, impossible de poser une vraie question sur les quantités, une autre recette ou une astuce) ;
3. **Voix robotique** de la synthèse Android.

Par ailleurs, l'utilisateur a confirmé disposer des **10 $/mois de crédits API** inclus dans son abonnement **Google AI Pro**, et a interrogé la pertinence d'un **wrapper d'`agy` (Antigravity CLI)**.

### 2. Décision Prise
Intégrer une session vocale **audio-vers-audio native** directement dans la PWA du carnet via la **Gemini Live Interactions API** (`gemini-live-1`, transport **WebRTC** avec collecte des candidats ICE et **bascule automatique WebSocket PCM 16 kHz / 24 kHz** en cas de blocage réseau/UDP) :
- **Backend (`POST /api/live-token`, `api/live-token.js`)** : protégé par `EDIT_PIN`, gère aussi bien le démarrage depuis l'accueil (mode recherche vocale) que depuis une fiche recette ouverte (avec contexte de la barre « En cuisine »), crée une interaction Live (`store: false`, `thinking_level: "low"`, 6 voix studio `fr-FR`, 6 outils + `google_search`) et émet un **jeton éphémère** (`auth_tokens/...`, TTL 1 h) + relais SDP de secours.
- **Interface PWA (`scripts/build_site.py` → `docs/index.html`)** :
  - Bouton **« Parler »** dans l'en-tête + bouton micro dans la barre de recherche + bouton **« Cuisiner en vocal »** sur chaque fiche recette.
  - Barre vocale flottante (`#voiceDock`, styles blindés `!important` contre `customSiteCss`) affichant l'état d'écoute, la transcription en direct, le choix de voix, les minuteurs visuels/sonores et le gros bouton **« Reprendre l'écoute »** en veille.
  - **Pilotage complet à la voix** : recherche & filtrage visible de la grille (`search_and_filter_carnet`), ouverture de fiche dans la barre « En cuisine » (`open_recipe`), navigation/surlignage d'étapes (`go_to_step`), cochage d'ingrédients (`toggle_ingredient`), minuteurs (`manage_timer`) et mise en veille (`pause_voice_session`).
  - **Sobriété des crédits (10 $/mois Pro)** : mise en veille automatique après 3 minutes de silence (`interaction.disconnect` : 0 crédit consommé pendant les cuissons, écran et minuteurs maintenus allumés, mémoire serveur conservée jusqu'à 1 h).
- **Nettoyage** : suppression des pages temporaires `docs/essai-ecoute.html` et `docs/essai-live.html` ; cache Service Worker (`docs/sw.js`) passé à `recettes-myriam-v5`.

### 3. Alternatives Rejetées
- **Wrapper d'`agy` CLI (`agy -p` / `agy acp`) sur LXC Proxmox** : Rejeté. Bien qu'`agy` CLI s'authentifie en OAuth sur l'abonnement Google AI Pro (contrairement au SDK Python `google-antigravity` qui exige `GEMINI_API_KEY`), il est 100 % texte (obligeant à conserver une chaîne `STT → Texte → Agent → Texte → TTS`), embarque un harnais d'agent de code lourd (~10k tokens système, 5 à 8 s de latence par tour incompatible avec la cuisine) et présente une fragilité OAuth / zone grise CGU en usage backend partagé.
- **Conserver uniquement `webkitSpeechRecognition` + `speechSynthesis` (`ADR-012`)** : Insuffisant face aux bips Android, à la voix robotique et à l'absence de compréhension libre.

---

## [ADR-015] Liste de courses : service séparé, par foyer, relié au carnet
- **Date** : 2026-12-24
- **Statut** : Accepté. Service en ligne (https://liste-courses-omega.vercel.app), carnet raccordé
- **Dépôts impactés** : `recette-myriam`, `liste-courses` (nouveau, `../liste-courses`)

### 1. Contexte & Problème
Depuis l'abandon de Mealie (`ADR-011`), la liste de courses n'a plus de support. Elle doit être partagée par les personnes du foyer, alimentée depuis le carnet (« ajoute tous les ingrédients de la recette X »), avec une seule liste courante. Plus tard, un second foyer utilisera aussi l'application, avec sa propre liste. Le carnet n'a qu'un `EDIT_PIN` commun, qui ne distingue ni les personnes ni les foyers.

### 2. Décisions Prises (choix de l'utilisateur)
- **Service séparé** : projet Vercel distinct + base Postgres. Exception à « tout dans Git » (`ADR-007`), limitée aux courses.
- **Foyers et personnes dès le départ**, dans ce service. Connexion par **lien d'invitation** personnel à usage unique, sans mot de passe ni email.
- **Recettes** : l'autre foyer consulte le même carnet en lecture seule. Le PIN de modification reste à Myriam.

### 3. Choix techniques
- Le carnet se relie depuis l'appareil d'une personne (`#courses=<code>` à usage unique, 10 min, avec confirmation) et garde un jeton à droits réduits : lire, ajouter, annuler son ajout.
- Trois outils (`add_recipe_to_shopping_list`, `add_shopping_items`, `get_shopping_list`) communs au chat (exécutés par `api/chat.js`) et à la voix (exécutés par le navigateur). Absents de `/api/mcp`, où personne n'est identifié.
- Redemander une recette déjà présente ne double pas la liste : l'assistant demande confirmation.
- Les quantités ne sont pas additionnées : les ingrédients sont du texte libre, et une somme fausse serait contraire à `ADR-004`.
- `courses_url` dans `data/site-config.json` active la fonction ; vide, rien ne s'affiche.

### 4. Alternatives Rejetées
- **Proxmox à la maison** : rien n'est exposé sur internet, il faudrait un VPN par téléphone, y compris dans l'autre foyer.
- **Compte Google** ou **code par foyer** : configuration plus lourde pour l'un, pas d'identité ni de révocation individuelle pour l'autre.
- **Stocker la liste dans Git** : un commit par article coché, conflits entre personnes, dépôt public.

### 5. Limites connues
- L'assistant (chat et voix) demande toujours le PIN de modification. Sans PIN, l'autre foyer pourra utiliser le bouton « Ajouter aux courses », pas la voix. À traiter quand sa participation se précisera.
- La tablette de cuisine est reliée au nom d'une seule personne : ses ajouts portent ce prénom.

---

## ADR-016 : Protections du carnet (2026-12-28)

- **Code de modification** : contrôle unique `authorizePin()` pour chat, voix et MCP, blocage d'une adresse 10 minutes après 8 codes faux. Le compteur vit dans l'instance ; une règle du pare-feu Vercel le complète (README). Le code n'est jamais accepté dans une adresse.
- **CSP** : `scripts/build_site.py` place l'empreinte de l'unique script dans la page. Conséquences : pas de deuxième `<script>`, pas d'attribut `onclick=`, et tout nouveau domaine appelé doit être ajouté dans `build_csp()`. Ne jamais modifier `docs/index.html` à la main : l'empreinte ne correspondrait plus et la page resterait vide.
- **Limite connue** : l'import par lien vérifie l'adresse avant de télécharger, sans figer la résolution DNS entre les deux.

---

## [ADR-017] Export de recettes depuis l'application / site Gemini vers le carnet (lien de partage & presse-papiers 1 touche)
- **Date** : 2026-12-29
- **Statut** : Accepté
- **Dépôts impactés** : `recette-myriam`

### 1. Contexte & Problème
Myriam utilise l'application / site **Gemini** pour discuter, explorer des idées et ajuster des recettes, puis souhaite exporter la recette retenue dans son carnet. Trois blocages empêchaient jusque-là un parcours fluide :
1. Les liens publics de discussion Gemini (`g.co/gemini/share/<id>` et `gemini.google.com/share/<id>`) renvoient une coquille HTML/JS vide (« Sign in » + vignette générique Gemini) que `url_importer.js` ne pouvait pas lire.
2. Le tiroir **Ajouter une recette** utilisait un champ `<input type="url">` refusant tout texte de recette copié depuis le bouton **Copier** de Gemini (pourtant la méthode la plus directe sur iPhone comme sur Android/PC, sans créer de lien public).
3. Le `share_target` Android (`handleIncomingShare`) jetait tout le texte d'une recette partagée dès qu'une URL source était citée au milieu du texte.

### 2. Décision Prise
Couvrir les deux gestes natifs de Gemini sur tous les appareils (Android, iPhone, tablette, PC) sans aucun réglage dans Gemini :
- **Décodage natif des discussions partagées Gemini (`api/_lib/url_importer.js`)** :
  - Détection de `g.co/gemini/share/<id>` et `gemini.google.com/(u/N/)?share/<id>` (y compris après redirection) et récupération côté serveur de la conversation complète via l'endpoint public `batchexecute` (`rpcids=ujx1Bf`), incluant tous les tours chronologiques, le candidat retenu (`rc_...`) et les éventuelles fiches **Gemini Canvas** (`cand[30]`), avec repli automatique `url_context` si le format interne évolue.
  - Message d'aide clair sans jargon si Myriam colle par erreur l'URL privée de la barre d'adresse (`gemini.google.com/app/...` ou `/gem/...`) ou un lien expiré.
  - Synthèse fidèle de la **version finale retenue** (intégrant tous les ajustements demandés au fil des échanges), typée `source_type: "gemini"` (`source_title: "Gemini"`), sans jamais attacher l'icône générique de Gemini comme photo de plat.
  - **Confidentialité (choix validé par l'utilisateur)** : le dépôt GitHub et le site étant publics, **aucune URL `gemini.google.com` ou `g.co/gemini` n'est enregistrée** dans `source_url` ni dans `notes` (`api/_lib/url_importer.js` + filtrage défensif dans `api/_lib/tools.js`). La conversation complète de Myriam ne devient jamais accessible depuis le site ou GitHub.
- **`share_target` PWA passé en `POST` (`multipart/form-data`) (`scripts/build_site.py`, `docs/sw.js` `v7`, `api/share-target.js`, `vercel.json`)** :
  - Suppression de toute limite de longueur d'URL (14 Ko en `GET` sur Vercel) lors du partage direct de longs textes depuis Gemini Android, et ouverture du partage direct de 1 à 4 captures d'écran / photos (`image/*` + extensions explicites) depuis Android vers *Recettes Myriam*.
  - Interception locale dans `docs/sw.js` (stockage éphémère dans `Cache Storage` puis redirection `303` vers `./?shared=1`), doublée d'un filet serveur sans état (`api/share-target.js`) si le partage survient à froid juste après l'installation avant activation du Service Worker, tout en conservant la compatibilité `GET ?share_text=…`.
- **Import en 1 touche par presse-papiers et texte complet (`scripts/build_site.py`, `api/chat.js`)** :
  - Nouveau bouton **« Coller depuis Gemini (texte ou lien copié) »** (`navigator.clipboard.readText()`) en tête du tiroir *Ajouter une recette*, complété par une zone `<textarea>` souple acceptant aussi bien un texte complet multi-lignes qu'un lien URL.
  - Correction de `buildImportPromptFromPayload` / `handleIncomingShare` et des consignes de `api/chat.js` pour qu'une recette collée ou partagée contenant un lien cité conserve l'intégralité du texte personnalisé par Myriam au lieu d'écraser ses quantités par la page citée.

### 3. Alternatives Rejetées
- **Connexion MCP directe dans l'app Gemini grand public (`/api/mcp`) comme unique voie** : toujours indisponible en France / en français sur les comptes personnels (`ADR-013`) ; `/api/mcp` reste prêt et expose déjà le nouveau `source_type: "gemini"`.
- **Lien Markdown cliquable généré par un Gem (`?import=...`)** : fragile (troncature des longues URLs dans l'interface Gemini Web/Mobile et limite de taille pour une recette complète) et oblige à utiliser un Gem spécifique au lieu du chat Gemini habituel.
