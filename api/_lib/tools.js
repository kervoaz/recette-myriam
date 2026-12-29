import { commitFilesAtomically, revertLastAssistantCommit } from "./github.js";
import { extractRecipeFromUrl, parseGeminiUrlInfo } from "./url_importer.js";

export const THEME_PRESETS = {
  terracotta: {
    label: "Terracotta chaleureux (original)",
    colors: {
      bg: "#FAF6F0",
      surface: "#FFFFFF",
      surface_soft: "#F3ECE2",
      ink: "#2A211B",
      ink_muted: "#6E6055",
      border: "#E5DACB",
      accent: "#B8533A",
      accent_soft: "#F8E8E3",
    },
  },
  sauge: {
    label: "Vert sauge doux",
    colors: {
      bg: "#F5F8F4",
      surface: "#FFFFFF",
      surface_soft: "#E9F0E7",
      ink: "#1F2A22",
      ink_muted: "#58685C",
      border: "#D4E0D1",
      accent: "#487456",
      accent_soft: "#E3EFE6",
    },
  },
  ardoise: {
    label: "Bleu ardoise",
    colors: {
      bg: "#F5F7FA",
      surface: "#FFFFFF",
      surface_soft: "#EAEFF5",
      ink: "#1E2631",
      ink_muted: "#5A6778",
      border: "#D5DFEC",
      accent: "#3A6289",
      accent_soft: "#E3EDF7",
    },
  },
  prune: {
    label: "Prune gourmand",
    colors: {
      bg: "#FAF5F7",
      surface: "#FFFFFF",
      surface_soft: "#F3E8EE",
      ink: "#2B1D25",
      ink_muted: "#6E5663",
      border: "#E6D3DC",
      accent: "#8D3B5E",
      accent_soft: "#F6E3EC",
    },
  },
  miel: {
    label: "Miel doré",
    colors: {
      bg: "#FCF8F0",
      surface: "#FFFFFF",
      surface_soft: "#F5ECDA",
      ink: "#2B2216",
      ink_muted: "#6E5F4B",
      border: "#E8D9BE",
      accent: "#A46414",
      accent_soft: "#F9ECD6",
    },
  },
  chocolat: {
    label: "Cacao & vanille",
    colors: {
      bg: "#FAF6F2",
      surface: "#FFFFFF",
      surface_soft: "#EFE7DF",
      ink: "#261C16",
      ink_muted: "#68584E",
      border: "#DFD1C5",
      accent: "#6E432A",
      accent_soft: "#EFE3DA",
    },
  },
};

const CANONICAL_CATEGORIES = [
  "Gâteaux & Pâtisseries",
  "Biscuits & Goûters",
  "Crèmes, Glaces & Desserts",
  "Pâtes, Brioches & Pains",
  "Entrées, Quiches & Tartes salées",
  "Plats salés",
  "Sauces, Confitures & Bases",
  "Boissons",
  "Autre",
];

function norm(str) {
  return String(str || "")
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[\u2018\u2019\u02bc\u00b4`]/g, "'") // apostrophes typographiques (claviers de téléphone)
    .replace(/œ/g, "oe")
    .replace(/æ/g, "ae")
    .trim();
}

function slugify(str) {
  return (
    norm(str)
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "") || "recette"
  );
}

function normalizeCategory(rawCat, existingRecipes = []) {
  if (!rawCat || !String(rawCat).trim()) return "Gâteaux & Pâtisseries";
  const targetNorm = norm(rawCat);
  const existingPool = [
    ...CANONICAL_CATEGORIES,
    ...existingRecipes.map((r) => r.category).filter(Boolean),
  ];
  const exact = existingPool.find((c) => norm(c) === targetNorm);
  if (exact) return exact;
  if (targetNorm.includes("gateau") || targetNorm.includes("cake") || targetNorm.includes("patisser")) {
    return "Gâteaux & Pâtisseries";
  }
  if (targetNorm.includes("quiche") || targetNorm.includes("tarte sale") || targetNorm.includes("entree")) {
    return "Entrées, Quiches & Tartes salées";
  }
  if (targetNorm.includes("plat") || targetNorm.includes("viande") || targetNorm.includes("poisson")) {
    return "Plats salés";
  }
  if (targetNorm.includes("pain") || targetNorm.includes("brioche") || targetNorm.includes("pate")) {
    return "Pâtes, Brioches & Pains";
  }
  if (targetNorm.includes("biscuit") || targetNorm.includes("gouter") || targetNorm.includes("cookie")) {
    return "Biscuits & Goûters";
  }
  if (targetNorm.includes("creme") || targetNorm.includes("glace") || targetNorm.includes("dessert")) {
    return "Crèmes, Glaces & Desserts";
  }
  if (targetNorm.includes("sauce") || targetNorm.includes("confiture") || targetNorm.includes("base")) {
    return "Sauces, Confitures & Bases";
  }
  if (targetNorm.includes("boisson") || targetNorm.includes("cocktail") || targetNorm.includes("jus")) {
    return "Boissons";
  }
  return String(rawCat).trim();
}

const isWebUrl = (value) => /^https?:\/\//i.test(String(value || ""));
const isStorableSourceUrl = (value) => Boolean(isWebUrl(value) && !parseGeminiUrlInfo(value));

function sanitizeNotesAgainstGeminiLinks(notes) {
  if (!Array.isArray(notes)) return [];
  return notes
    .map((n) =>
      String(n || "")
        .replace(/https?:\/\/(?:www\.)?(?:gemini\.google\.com|bard\.google\.com|g\.co\/gemini)\/\S+/gi, "")
        .replace(/\s{2,}/g, " ")
        .trim()
    )
    .filter(Boolean);
}

export function findRecipe(recipes, query) {
  if (!query) return null;
  const q = norm(query);
  return (
    recipes.find((r) => norm(r.id) === q || norm(r.slug) === q) ||
    recipes.find((r) => norm(r.title) === q) ||
    recipes.find((r) => norm(r.title).includes(q) || norm(r.slug).includes(q))
  );
}

export const GEMINI_FUNCTION_DECLARATIONS = [
  {
    name: "list_recipes",
    description:
      "Liste les recettes du carnet avec leur titre, catégorie, statut (complete, a_verifier, incomplete) et nombre de points à vérifier. Utile pour faire le point ou chercher des recettes.",
    parameters: {
      type: "OBJECT",
      properties: {
        status: {
          type: "STRING",
          description: "Filtrer par statut : 'incomplete', 'a_verifier', 'complete', ou vide pour toutes.",
        },
        category: {
          type: "STRING",
          description: "Filtrer par catégorie (optionnel).",
        },
        query: {
          type: "STRING",
          description: "Mot-clé dans le titre ou les ingrédients (optionnel).",
        },
      },
    },
  },
  {
    name: "get_recipe",
    description:
      "Récupère tous les détails d'une recette (ingrédients, étapes, temps, température, notes, statut, points à vérifier, lien source et photos).",
    parameters: {
      type: "OBJECT",
      properties: {
        recipe: {
          type: "STRING",
          description: "Titre, slug ou identifiant de la recette.",
        },
      },
      required: ["recipe"],
    },
  },
  {
    name: "get_next_recipe_to_review",
    description:
      "Trouve la prochaine recette incomplète ou à vérifier pour guider Myriam pas à pas.",
    parameters: {
      type: "OBJECT",
      properties: {
        skip_slugs: {
          type: "ARRAY",
          items: { type: "STRING" },
          description: "Slugs de recettes à passer si Myriam veut voir la suivante.",
        },
      },
    },
  },
  {
    name: "extract_recipe_from_url",
    description:
      "Lit et extrait fidèlement une recette depuis un lien internet (URL) : lien de discussion partagée Gemini (g.co/gemini/share/... ou gemini.google.com/share/...), page web / blog / site de cuisine (texte), lien vers une image ou fiche PDF, ou lien vers une vidéo (YouTube, Shorts, TikTok, Instagram Reel, vidéo directe). À appeler quand Myriam envoie un lien URL à importer.",
    parameters: {
      type: "OBJECT",
      properties: {
        url: {
          type: "STRING",
          description: "L'URL complète fournie par Myriam (http:// ou https://).",
        },
      },
      required: ["url"],
    },
  },
  {
    name: "update_recipe",
    description:
      "Modifie une recette existante selon les indications confirmées par Myriam. Ne fournis que les champs qui changent. Si tous les doutes sont levés et que la recette a ses ingrédients et étapes, passe status à 'complete' et issues à [].",
    parameters: {
      type: "OBJECT",
      properties: {
        recipe: {
          type: "STRING",
          description: "Identifiant, slug ou titre actuel de la recette à modifier.",
        },
        title: { type: "STRING", description: "Nouveau titre (optionnel)." },
        category: {
          type: "STRING",
          description:
            "Catégorie ('Gâteaux & Pâtisseries', 'Biscuits & Goûters', 'Crèmes, Glaces & Desserts', 'Pâtes, Brioches & Pains', 'Entrées, Quiches & Tartes salées', 'Plats salés', 'Sauces, Confitures & Bases', 'Boissons', 'Autre').",
        },
        appliance: {
          type: "STRING",
          description: "Appareil principal (ex: 'Four', 'Thermomix', 'Airfryer', 'KitchenAid', 'Machine à pain', 'Casserole / Poêle', 'Sans cuisson' ou vide).",
        },
        servings: { type: "STRING", description: "Portions / nombre de personnes (ex: '6 personnes', '12 pièces')." },
        prep_time: { type: "STRING", description: "Temps de préparation (ex: '15 min')." },
        cook_time: { type: "STRING", description: "Temps de cuisson (ex: '35 min')." },
        rest_time: { type: "STRING", description: "Temps de repos (ex: '1 h')." },
        temperature: { type: "STRING", description: "Température de cuisson (ex: '180°C')." },
        ingredients: {
          type: "ARRAY",
          items: { type: "STRING" },
          description:
            "Liste complète mise à jour des ingrédients (utiliser '## Sous-partie' pour un sous-titre de section si besoin).",
        },
        steps: {
          type: "ARRAY",
          items: { type: "STRING" },
          description: "Liste complète mise à jour des étapes de préparation dans l'ordre.",
        },
        notes: {
          type: "ARRAY",
          items: { type: "STRING" },
          description: "Astuces ou remarques personnelles de Myriam.",
        },
        tags: {
          type: "ARRAY",
          items: { type: "STRING" },
          description: "Mots-clés de recherche.",
        },
        status: {
          type: "STRING",
          description: "'complete', 'a_verifier' ou 'incomplete'.",
        },
        issues: {
          type: "ARRAY",
          items: { type: "STRING" },
          description: "Liste des points restant à vérifier (mettre [] si la recette est complète).",
        },
        source_url: {
          type: "STRING",
          description: "Lien URL d'origine si la recette provient d'un site, d'une image ou d'une vidéo en ligne.",
        },
        source_type: {
          type: "STRING",
          description: "Type de source : 'photo', 'web', 'image', 'video', 'pdf' ou 'gemini'.",
        },
        source_title: {
          type: "STRING",
          description: "Nom court de la source (ex: 'Discussion Gemini', 'Vidéo YouTube', 'Marmiton').",
        },
        attach_uploaded_photo: {
          type: "BOOLEAN",
          description:
            "Mettre à true si Myriam vient d'envoyer une ou plusieurs photos dans ce message à attacher à la fiche recette.",
        },
        attach_source_image: {
          type: "BOOLEAN",
          description:
            "Mettre à true après extract_recipe_from_url si une image extraite du lien peut être enregistrée sur la fiche.",
        },
        summary_of_change: {
          type: "STRING",
          description: "Résumé court en français de la modification (ex: 'Mise à jour cuisson Tajine de poulet').",
        },
      },
      required: ["recipe", "summary_of_change"],
    },
  },
  {
    name: "add_recipe",
    description:
      "Ajoute une toute nouvelle recette dans le carnet (dictée, photographiée ou importée depuis un lien texte / image / vidéo).",
    parameters: {
      type: "OBJECT",
      properties: {
        title: { type: "STRING", description: "Titre de la nouvelle recette." },
        category: {
          type: "STRING",
          description:
            "Catégorie ('Gâteaux & Pâtisseries', 'Biscuits & Goûters', 'Crèmes, Glaces & Desserts', 'Pâtes, Brioches & Pains', 'Entrées, Quiches & Tartes salées', 'Plats salés', 'Sauces, Confitures & Bases', 'Boissons', 'Autre').",
        },
        appliance: { type: "STRING" },
        servings: { type: "STRING" },
        prep_time: { type: "STRING" },
        cook_time: { type: "STRING" },
        rest_time: { type: "STRING" },
        temperature: { type: "STRING" },
        ingredients: { type: "ARRAY", items: { type: "STRING" } },
        steps: { type: "ARRAY", items: { type: "STRING" } },
        notes: { type: "ARRAY", items: { type: "STRING" } },
        tags: { type: "ARRAY", items: { type: "STRING" } },
        status: {
          type: "STRING",
          description: "'complete' si tout y est, sinon 'a_verifier' ou 'incomplete'.",
        },
        issues: { type: "ARRAY", items: { type: "STRING" } },
        source_url: {
          type: "STRING",
          description: "Lien URL d'origine si la recette a été importée depuis un site, une image ou une vidéo.",
        },
        source_type: {
          type: "STRING",
          description: "Type de source : 'photo', 'web', 'image', 'video', 'pdf' ou 'gemini'.",
        },
        source_title: {
          type: "STRING",
          description: "Nom court de la source (ex: 'Discussion Gemini', 'Vidéo YouTube', 'Blog cuisine').",
        },
        attach_uploaded_photo: {
          type: "BOOLEAN",
          description: "Mettre à true si Myriam a envoyé une ou plusieurs photos de cette recette à conserver sur la fiche.",
        },
        attach_source_image: {
          type: "BOOLEAN",
          description: "Mettre à true pour attacher l'image récupérée depuis le lien URL (si disponible).",
        },
      },
      required: ["title", "category", "ingredients", "steps"],
    },
  },
  {
    name: "delete_recipe",
    description:
      "Supprime une recette du carnet (uniquement si Myriam demande explicitement de la supprimer, par exemple un doublon).",
    parameters: {
      type: "OBJECT",
      properties: {
        recipe: { type: "STRING", description: "Identifiant, slug ou titre de la recette." },
        reason: { type: "STRING", description: "Raison de la suppression." },
      },
      required: ["recipe"],
    },
  },
  {
    name: "get_site_config",
    description:
      "Lit les réglages actuels du site (titre, sous-titre, message d'accueil, thème de couleurs, taille de police, CSS personnalisé) ainsi que la liste des thèmes prédéfinis.",
    parameters: {
      type: "OBJECT",
      properties: {},
    },
  },
  {
    name: "update_site_config",
    description:
      "Modifie l'apparence ou les textes du site : titre, sous-titre, message d'accueil, thème de couleurs ('terracotta', 'sauge', 'ardoise', 'prune', 'miel', 'chocolat'), couleurs sur mesure, taille d'écriture ('normal', 'large', 'xlarge'), police des titres ('serif' ou 'sans') ou CSS personnalisé (custom_css) pour ajuster librement la mise en page.",
    parameters: {
      type: "OBJECT",
      properties: {
        title: { type: "STRING", description: "Titre principal affiché en haut du site." },
        short_title: { type: "STRING", description: "Nom court de l'application sur téléphone." },
        subtitle: {
          type: "STRING",
          description: "Sous-titre personnalisé sous le titre (laisser vide pour afficher le compteur automatique des recettes).",
        },
        welcome_tip: { type: "STRING", description: "Phrase d'accueil au-dessus de la grille de recettes." },
        search_placeholder: { type: "STRING", description: "Texte indicatif dans la barre de recherche." },
        theme: {
          type: "STRING",
          description: "Thème prédéfini : 'terracotta', 'sauge', 'ardoise', 'prune', 'miel' ou 'chocolat'.",
        },
        font_scale: {
          type: "STRING",
          description: "Taille générale du texte : 'normal', 'large' (plus grand) ou 'xlarge' (très lisible).",
        },
        heading_style: {
          type: "STRING",
          description: "'serif' (style livre de cuisine classique) ou 'sans' (moderne épuré).",
        },
        accent_color: {
          type: "STRING",
          description: "Couleur principale personnalisée en hexadécimal (ex: '#5B7F67') si Myriam veut une nuance précise.",
        },
        bg_color: {
          type: "STRING",
          description: "Couleur de fond de page en hexadécimal (ex: '#FAF6F0').",
        },
        custom_css: {
          type: "STRING",
          description:
            "Règles CSS additionnelles propres pour ajuster la mise en page du site selon la demande de Myriam (passer '' pour réinitialiser).",
        },
        summary_of_change: {
          type: "STRING",
          description: "Résumé court de la modification du site.",
        },
      },
      required: ["summary_of_change"],
    },
  },
  {
    name: "revert_last_change",
    description:
      "Annule la toute dernière modification enregistrée par l'assistant (recette ou apparence du site) si Myriam change d'avis ou veut revenir en arrière.",
    parameters: {
      type: "OBJECT",
      properties: {},
    },
  },
];

function normalizeUploadedImages(uploadedInput) {
  if (!uploadedInput) return [];
  const arr = Array.isArray(uploadedInput) ? uploadedInput : [uploadedInput];
  return arr
    .filter((img) => img && typeof img.dataBase64 === "string" && img.dataBase64.length > 0)
    .map((img) => ({
      mimeType: img.mimeType || "image/jpeg",
      dataBase64: img.dataBase64,
    }));
}

/**
 * Create a mutable execution session so multiple tool calls in a single chat turn
 * accumulate cleanly and produce at most ONE atomic Git commit.
 */
export function createToolSession(initialState, uploadedInput = null, options = {}) {
  const uploadedImages = normalizeUploadedImages(uploadedInput);
  const session = {
    recipes: structuredClone(initialState.recipes || []),
    siteConfig: structuredClone(initialState.siteConfig || {}),
    recipesDirty: false,
    configDirty: false,
    extraFiles: [],
    summaries: [],
    focusRecipeSlug: null,
    revertedResult: null,
    uploadedImages, // Array<{ mimeType, dataBase64 }>
    lastFetchedSource: null, // { url, type, title, image }
    apiKey: options.apiKey || process.env.GEMINI_API_KEY || "",
    model: options.model || process.env.GEMINI_MODEL || "gemini-flash-latest",
  };

  function nextImagePageNumber() {
    return (
      Math.max(
        115,
        ...session.recipes.flatMap((r) => (r.source_pages || []).map((p) => Number(p.page) || 0))
      ) + 1
    );
  }

  function extForMime(mimeType) {
    const m = String(mimeType || "").toLowerCase();
    if (m.includes("png")) return "png";
    if (m.includes("webp")) return "webp";
    return "jpg";
  }

  function attachBinaryImagesToRecipe(recipeObj, imagesToAttach, labelPrefix = "ajout") {
    if (!Array.isArray(imagesToAttach) || imagesToAttach.length === 0) return [];
    recipeObj.source_pages = recipeObj.source_pages || [];
    const attached = [];
    const stamp = Date.now().toString(36);

    imagesToAttach.forEach((img, idx) => {
      if (!img || !img.dataBase64) return;
      const ext = extForMime(img.mimeType);
      const suffix = imagesToAttach.length > 1 ? `-${idx + 1}` : "";
      const fileName = `${labelPrefix}-${recipeObj.slug}-${stamp}${suffix}.${ext}`;
      const relImage = `images/${fileName}`;
      session.extraFiles.push({
        path: `docs/${relImage}`,
        content: img.dataBase64,
        encoding: "base64",
      });
      const pageNum = nextImagePageNumber();
      recipeObj.source_pages.push({
        page: pageNum,
        image: relImage,
        original_file: fileName,
        kind: "imported",
      });
      attached.push(relImage);
    });

    return attached;
  }

  async function executeTool(name, args = {}) {
    switch (name) {
      case "list_recipes": {
        let list = session.recipes;
        if (args.status) {
          list = list.filter((r) => r.status === args.status);
        }
        if (args.category) {
          const c = norm(args.category);
          list = list.filter((r) => norm(r.category).includes(c));
        }
        if (args.query) {
          const q = norm(args.query);
          list = list.filter(
            (r) =>
              norm(r.title).includes(q) ||
              (r.ingredients || []).some((i) => norm(i).includes(q)) ||
              (r.tags || []).some((t) => norm(t).includes(q))
          );
        }
        const counts = {
          total: session.recipes.length,
          complete: session.recipes.filter((r) => r.status === "complete").length,
          a_verifier: session.recipes.filter((r) => r.status === "a_verifier").length,
          incomplete: session.recipes.filter((r) => r.status === "incomplete").length,
        };
        return {
          counts,
          matching: list.length,
          recipes: list.map((r) => ({
            id: r.id,
            slug: r.slug,
            title: r.title,
            category: r.category,
            status: r.status,
            issues_count: (r.issues || []).length,
            issues: r.issues || [],
            pages: (r.source_pages || []).map((p) => p.page),
            source_url: r.source_url || null,
            source_type: r.source_type || null,
          })),
        };
      }

      case "get_recipe": {
        const found = findRecipe(session.recipes, args.recipe);
        if (!found) {
          return { error: `Aucune recette trouvée pour « ${args.recipe} ».` };
        }
        session.focusRecipeSlug = found.slug;
        return { recipe: found };
      }

      case "get_next_recipe_to_review": {
        const skipped = new Set((args.skip_slugs || []).map((s) => norm(s)));
        const incompletes = session.recipes.filter(
          (r) => r.status === "incomplete" && !skipped.has(norm(r.slug))
        );
        const aVerifier = session.recipes.filter(
          (r) => r.status === "a_verifier" && !skipped.has(norm(r.slug))
        );
        const next = incompletes[0] || aVerifier[0] || null;
        if (next) {
          session.focusRecipeSlug = next.slug;
        }
        return {
          remaining_incomplete: session.recipes.filter((r) => r.status === "incomplete").length,
          remaining_a_verifier: session.recipes.filter((r) => r.status === "a_verifier").length,
          next_recipe: next,
        };
      }

      case "extract_recipe_from_url": {
        const rawUrl = String(args.url || "").trim();
        if (!rawUrl) {
          return { error: "Aucun lien URL fourni." };
        }
        const res = await extractRecipeFromUrl(rawUrl, {
          apiKey: session.apiKey,
          model: session.model,
        });
        session.lastFetchedSource = {
          url: res.source_url,
          type: res.source_type,
          title: res.source_title,
          platform: res.source_platform || null,
          image: res.fetchedImage || null,
        };
        return {
          ok: Boolean(res.extracted_recipe?.found_recipe),
          source_url: res.source_url,
          source_type: res.source_type,
          source_platform: res.source_platform || null,
          source_title: res.source_title,
          has_storable_image: Boolean(res.fetchedImage),
          extracted_recipe: res.extracted_recipe,
        };
      }

      case "update_recipe": {
        const target = findRecipe(session.recipes, args.recipe);
        if (!target) {
          return { error: `Impossible de trouver la recette « ${args.recipe} ».` };
        }
        if (args.title && args.title.trim()) {
          target.title = args.title.trim();
          target.title_inferred = false;
        }
        if (args.category !== undefined) {
          target.category = args.category
            ? normalizeCategory(args.category, session.recipes)
            : target.category;
        }
        const scalarFields = [
          "appliance",
          "servings",
          "prep_time",
          "cook_time",
          "rest_time",
          "temperature",
          "source_url",
          "source_type",
          "source_title",
        ];
        for (const f of scalarFields) {
          if (f === "source_url" && args[f] && !isStorableSourceUrl(args[f])) {
            if (parseGeminiUrlInfo(args[f]) && !args.source_type && !target.source_type) {
              target.source_type = "gemini";
              target.source_title = target.source_title || "Gemini";
            }
            continue;
          }
          if (args[f] !== undefined) {
            target[f] = args[f] === "" ? null : args[f];
          }
        }
        if (Array.isArray(args.ingredients)) target.ingredients = args.ingredients;
        if (Array.isArray(args.steps)) target.steps = args.steps;
        if (Array.isArray(args.notes)) target.notes = sanitizeNotesAgainstGeminiLinks(args.notes);
        if (Array.isArray(args.tags)) target.tags = args.tags;

        if (args.status && ["complete", "a_verifier", "incomplete"].includes(args.status)) {
          target.status = args.status;
          if (args.status === "complete" && args.issues === undefined) {
            target.issues = [];
          }
        }
        if (Array.isArray(args.issues)) {
          target.issues = args.issues;
        }

        const attachedPhotos = [];
        if (args.attach_uploaded_photo && session.uploadedImages.length > 0) {
          attachedPhotos.push(...attachBinaryImagesToRecipe(target, session.uploadedImages, "ajout"));
        }
        if (args.attach_source_image && session.lastFetchedSource?.image) {
          attachedPhotos.push(
            ...attachBinaryImagesToRecipe(target, [session.lastFetchedSource.image], "import")
          );
        }

        session.recipesDirty = true;
        session.focusRecipeSlug = target.slug;
        session.summaries.push(args.summary_of_change || `Mise à jour de ${target.title}`);
        return {
          ok: true,
          updated_recipe: target,
          attached_photos: attachedPhotos,
        };
      }

      case "add_recipe": {
        const maxNum = session.recipes.reduce((acc, r) => {
          const m = /^r-(\d+)$/.exec(r.id || "");
          return m ? Math.max(acc, Number(m[1])) : acc;
        }, 0);
        const newId = `r-${String(maxNum + 1).padStart(2, "0")}`;
        let baseSlug = slugify(args.title);
        let slug = baseSlug;
        let n = 2;
        while (session.recipes.some((r) => r.slug === slug)) {
          slug = `${baseSlug}-${n++}`;
        }

        const isGeminiSource =
          args.source_type === "gemini" ||
          session.lastFetchedSource?.type === "gemini" ||
          Boolean(args.source_url && parseGeminiUrlInfo(args.source_url));

        const resolvedSourceUrl = isGeminiSource
          ? null
          : (isStorableSourceUrl(args.source_url) && args.source_url) ||
            (isStorableSourceUrl(session.lastFetchedSource?.url) && session.lastFetchedSource.url) ||
            null;
        const resolvedSourceType = isGeminiSource
          ? "gemini"
          : args.source_type ||
            session.lastFetchedSource?.type ||
            (session.uploadedImages.length > 0 ? "photo" : null);
        const resolvedSourceTitle = isGeminiSource
          ? "Gemini"
          : args.source_title || session.lastFetchedSource?.title || null;

        const newRecipe = {
          id: newId,
          slug,
          title: args.title.trim(),
          title_inferred: false,
          category: normalizeCategory(args.category, session.recipes),
          tags: Array.isArray(args.tags) ? args.tags : [],
          appliance: args.appliance || null,
          servings: args.servings || null,
          prep_time: args.prep_time || null,
          cook_time: args.cook_time || null,
          rest_time: args.rest_time || null,
          temperature: args.temperature || null,
          ingredients: Array.isArray(args.ingredients) ? args.ingredients : [],
          steps: Array.isArray(args.steps) ? args.steps : [],
          notes: sanitizeNotesAgainstGeminiLinks(args.notes),
          status: args.status || "complete",
          issues: Array.isArray(args.issues) ? args.issues : [],
          source_pages: [],
          ...(resolvedSourceUrl ? { source_url: resolvedSourceUrl } : {}),
          ...(resolvedSourceType ? { source_type: resolvedSourceType } : {}),
          ...(resolvedSourceTitle ? { source_title: resolvedSourceTitle } : {}),
        };

        if (args.attach_uploaded_photo || session.uploadedImages.length > 0) {
          attachBinaryImagesToRecipe(newRecipe, session.uploadedImages, "ajout");
        } else if (
          (args.attach_source_image || session.lastFetchedSource?.type === "image") &&
          session.lastFetchedSource?.image
        ) {
          attachBinaryImagesToRecipe(newRecipe, [session.lastFetchedSource.image], "import");
        }

        session.recipes.push(newRecipe);
        session.recipesDirty = true;
        session.focusRecipeSlug = newRecipe.slug;
        session.summaries.push(`Ajout de la recette « ${newRecipe.title} »`);
        return { ok: true, added_recipe: newRecipe };
      }

      case "delete_recipe": {
        const target = findRecipe(session.recipes, args.recipe);
        if (!target) {
          return { error: `Recette « ${args.recipe} » introuvable.` };
        }
        session.recipes = session.recipes.filter((r) => r.id !== target.id);
        session.recipesDirty = true;
        session.summaries.push(`Suppression de « ${target.title} »`);
        return { ok: true, deleted_title: target.title };
      }

      case "get_site_config": {
        return {
          site_config: session.siteConfig,
          available_themes: Object.entries(THEME_PRESETS).map(([key, val]) => ({
            id: key,
            label: val.label,
            accent: val.colors.accent,
            bg: val.colors.bg,
          })),
        };
      }

      case "update_site_config": {
        const cfg = session.siteConfig;
        if (args.title !== undefined && args.title.trim()) cfg.title = args.title.trim();
        if (args.short_title !== undefined && args.short_title.trim()) {
          cfg.short_title = args.short_title.trim();
        }
        if (args.subtitle !== undefined) cfg.subtitle = args.subtitle;
        if (args.welcome_tip !== undefined) cfg.welcome_tip = args.welcome_tip;
        if (args.search_placeholder !== undefined) cfg.search_placeholder = args.search_placeholder;
        if (args.font_scale && ["normal", "large", "xlarge"].includes(args.font_scale)) {
          cfg.font_scale = args.font_scale;
        }
        if (args.heading_style && ["serif", "sans"].includes(args.heading_style)) {
          cfg.heading_style = args.heading_style;
        }
        if (args.theme && THEME_PRESETS[args.theme]) {
          cfg.theme = args.theme;
          cfg.colors = { ...THEME_PRESETS[args.theme].colors };
        }
        cfg.colors = cfg.colors || { ...THEME_PRESETS.terracotta.colors };
        if (args.accent_color && /^#[0-9a-fA-F]{6}$/.test(args.accent_color.trim())) {
          cfg.colors.accent = args.accent_color.trim();
        }
        if (args.bg_color && /^#[0-9a-fA-F]{6}$/.test(args.bg_color.trim())) {
          cfg.colors.bg = args.bg_color.trim();
        }
        if (args.custom_css !== undefined) {
          if (String(args.custom_css).includes("<")) {
            return { error: "Le CSS ne peut pas contenir de balise." };
          }
          cfg.custom_css = args.custom_css;
        }

        session.configDirty = true;
        session.summaries.push(args.summary_of_change || "Personnalisation du site");
        return { ok: true, site_config: cfg };
      }

      case "revert_last_change": {
        const res = await revertLastAssistantCommit();
        if (res.reverted && res.state) {
          session.recipes = res.state.recipes;
          session.siteConfig = res.state.siteConfig;
          session.recipesDirty = false;
          session.configDirty = false;
          session.extraFiles = [];
          session.summaries = [];
          session.revertedResult = res;
        }
        return {
          reverted: res.reverted,
          undone_message: res.undoneMessage || null,
          reason: res.reason || null,
        };
      }

      default:
        return { error: `Outil inconnu : ${name}` };
    }
  }

  async function flushCommitIfNeeded() {
    if (session.revertedResult) {
      return {
        updated: true,
        commitSha: session.revertedResult.commitSha,
        canUndo: session.revertedResult.state?.canUndo || false,
        summary: `Annulation : ${session.revertedResult.undoneMessage}`,
      };
    }
    if (!session.recipesDirty && !session.configDirty && session.extraFiles.length === 0) {
      return { updated: false };
    }

    const files = [...session.extraFiles];
    if (session.recipesDirty) {
      files.push({
        path: "data/recipes.json",
        content: JSON.stringify(session.recipes, null, 2) + "\n",
      });
    }
    if (session.configDirty) {
      files.push({
        path: "data/site-config.json",
        content: JSON.stringify(session.siteConfig, null, 2) + "\n",
      });
    }

    const summary = session.summaries.join(" · ") || "Mise à jour du carnet";
    const commit = await commitFilesAtomically(files, summary);
    return {
      updated: true,
      commitSha: commit.commitSha,
      canUndo: commit.canUndo,
      summary,
    };
  }

  return {
    session,
    executeTool,
    flushCommitIfNeeded,
  };
}
