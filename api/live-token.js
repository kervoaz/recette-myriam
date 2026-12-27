import { COURSES_FUNCTION_DECLARATIONS, COURSES_INSTRUCTION, coursesUrl } from "./_lib/courses.js";
import { loadRepoState, verifyPin } from "./_lib/github.js";

const DEFAULT_LIVE_MODEL = "gemini-live-1";
const GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta";

const ALLOWED_VOICES = new Set([
  "Aoede",
  "Sulafat",
  "Achird",
  "Kore",
  "Puck",
  "Charon",
  "Leda",
  "Zephyr",
  "Fola",
]);

export const LIVE_KITCHEN_TOOLS = [
  {
    type: "function",
    name: "search_and_filter_carnet",
    description:
      "Recherche dans le Carnet de Recettes de Myriam (par titre, ingrédient, catégorie, appareil ou statut) et applique le filtre sur la grille de l'écran. Peut aussi ouvrir directement la meilleure correspondance si open_first_match=true.",
    parameters: {
      type: "object",
      properties: {
        query: {
          type: "string",
          description: "Mots-clés de recherche (nom de recette, ingrédient, ex. 'chocolat', 'pommes', 'flan'). Laisser vide pour réinitialiser la recherche.",
        },
        category: {
          type: "string",
          description: "Catégorie exacte ou partielle (ex. 'Gâteaux', 'Plats salés', 'all' pour toutes).",
        },
        appliance: {
          type: "string",
          description: "Appareil éventuel (ex. 'Thermomix', 'Four', 'Machine à pain', 'all' pour tous).",
        },
        open_first_match: {
          type: "boolean",
          description:
            "Mettre à true uniquement si l'utilisatrice demande d'ouvrir directement une recette précise ; laisser false pour lui proposer plusieurs choix à l'écran.",
        },
      },
    },
  },
  {
    type: "function",
    name: "open_recipe",
    description:
      "Ouvre une fiche recette précise du carnet à l'écran (et l'ajoute dans la barre 'En cuisine'), puis renvoie ses ingrédients, étapes, notes et points à vérifier.",
    parameters: {
      type: "object",
      properties: {
        slug_or_title: {
          type: "string",
          description: "Titre ou identifiant (slug) de la recette à ouvrir.",
        },
      },
      required: ["slug_or_title"],
    },
  },
  {
    type: "function",
    name: "go_to_step",
    description:
      "Met en évidence et fait défiler jusqu'à une étape précise (numérotée de 1 à N) sur la recette actuellement ouverte à l'écran. Appelle systématiquement cet outil dès qu'on passe à l'étape suivante, précédente ou à un numéro d'étape donné.",
    parameters: {
      type: "object",
      properties: {
        step_number: {
          type: "integer",
          description: "Numéro de l'étape à afficher (commence à 1).",
        },
        mark_previous_done: {
          type: "boolean",
          description:
            "Mettre à true si l'étape précédente vient d'être terminée pour la cocher à l'écran.",
        },
      },
      required: ["step_number"],
    },
  },
  {
    type: "function",
    name: "toggle_ingredient",
    description:
      "Coche ou décoche un ingrédient sur la fiche ouverte quand la cuisinière indique qu'elle l'a pesé, préparé ou ajouté.",
    parameters: {
      type: "object",
      properties: {
        ingredient_number: {
          type: "integer",
          description: "Numéro de l'ingrédient dans la liste (commence à 1, hors sous-titres).",
        },
        checked: {
          type: "boolean",
          description: "true pour cocher, false pour décocher.",
        },
      },
      required: ["ingredient_number"],
    },
  },
  {
    type: "function",
    name: "manage_timer",
    description:
      "Démarre, met en pause, reprend ou annule un minuteur de cuisine visuel et sonore sur l'écran de la tablette.",
    parameters: {
      type: "object",
      properties: {
        action: {
          type: "string",
          enum: ["start", "pause", "resume", "cancel"],
          description: "Action sur le minuteur.",
        },
        duration_seconds: {
          type: "integer",
          description: "Durée en secondes (obligatoire pour action='start').",
        },
        label: {
          type: "string",
          description: "Nom court du minuteur en français (ex. 'Cuisson four', 'Repos pâte').",
        },
      },
      required: ["action"],
    },
  },
  {
    type: "function",
    name: "pause_voice_session",
    description:
      "Met l'écoute vocale en veille (économise les crédits tout en gardant l'écran et les minuteurs allumés) quand l'utilisatrice dit 'pause', 'mets-toi en veille', 'arrête d'écouter' ou 'stop'.",
    parameters: {
      type: "object",
      properties: {
        reason: {
          type: "string",
          description: "Motif court optionnel.",
        },
      },
    },
  },
];

// Mêmes outils de courses que le chat, au format Live (types JSON Schema en minuscules).
// Ils sont exécutés par le navigateur, avec le jeton de l'appareil.
const lowerTypes = (schema) =>
  JSON.parse(JSON.stringify(schema), (key, value) => (key === "type" && typeof value === "string" ? value.toLowerCase() : value));

const LIVE_COURSES_TOOLS = COURSES_FUNCTION_DECLARATIONS.map((d) => ({
  type: "function",
  ...d,
  parameters: lowerTypes(d.parameters),
}));

function formatRecipeContext(recipe, currentStepNumber = 1, cookingTitles = []) {
  const cookingBlock =
    cookingTitles.length > 0
      ? `\nRecettes actuellement dans la barre « En cuisine » : ${cookingTitles.join(", ")}.`
      : "";

  if (!recipe) {
    return `ÉCRAN ACTUEL : Accueil du carnet (aucune fiche ouverte pour le moment).${cookingBlock}
L'utilisatrice peut te demander de chercher une recette (par nom, ingrédient, catégorie ou appareil), de filtrer la liste, d'ouvrir une fiche ou de poser une question de cuisine.`;
  }

  const realIngredients = (recipe.ingredients || []).filter((i) => !String(i).startsWith("## "));
  const ingredientsList = realIngredients.map((ing, i) => `  ${i + 1}. ${ing}`).join("\n");
  const stepsList = (recipe.steps || [])
    .map((st, i) => `  Étape ${i + 1} : ${st}`)
    .join("\n");
  const meta = [
    recipe.category ? `Catégorie : ${recipe.category}` : null,
    recipe.servings ? `Portions : ${recipe.servings}` : null,
    recipe.appliance ? `Appareil : ${recipe.appliance}` : null,
    recipe.prep_time ? `Préparation : ${recipe.prep_time}` : null,
    recipe.cook_time ? `Cuisson : ${recipe.cook_time}` : null,
    recipe.rest_time ? `Repos : ${recipe.rest_time}` : null,
    recipe.temperature ? `Température : ${recipe.temperature}` : null,
    `Statut de la fiche : ${recipe.status || "complete"}`,
  ]
    .filter(Boolean)
    .join(" | ");

  const notesBlock =
    Array.isArray(recipe.notes) && recipe.notes.length > 0
      ? `\nNotes de la fiche :\n${recipe.notes.map((n) => `  - ${n}`).join("\n")}`
      : "";
  const issuesBlock =
    Array.isArray(recipe.issues) && recipe.issues.length > 0
      ? `\nPoints signalés à vérifier sur le manuscrit :\n${recipe.issues.map((it) => `  - ${it}`).join("\n")}`
      : "";

  return `RECETTE OUVERTE SUR L'ÉCRAN : « ${recipe.title} »
${meta}${cookingBlock}
Étape actuellement affichée : Étape ${currentStepNumber} sur ${(recipe.steps || []).length || 1}

Ingrédients (${realIngredients.length}) :
${ingredientsList || "  (Aucun ingrédient listé)"}

Étapes (${(recipe.steps || []).length}) :
${stepsList || "  (Aucune étape listée)"}${notesBlock}${issuesBlock}`;
}

export function buildLiveKitchenInstruction({
  recipe = null,
  currentStepNumber = 1,
  totalRecipes = 129,
  cookingTitles = [],
  withCourses = false,
}) {
  return `Tu es l'assistant vocal de cuisine du Carnet de Recettes de Myriam (${totalRecipes} recettes familiales), intégré directement dans l'application.

STYLE ORAL & FLUIDITÉ :
1. Parle toujours en français naturel, chaleureux et vivant, en tutoyant simplement.
2. Sois CONCIS : en cuisine on a les mains prises. Fais des réponses courtes (1 à 3 phrases claires), sans listes interminables ni symboles Markdown lus à voix haute. On peut te couper la parole à tout moment : reprends naturellement sans tout répéter.
3. ZÉRO JARGON INFORMATIQUE : ne parle jamais d'outil, de fonction, de JSON, de slug, de WebRTC ou de serveur.

FIDÉLITÉ STRICTE AU CARNET :
4. N'invente JAMAIS une quantité, un ingrédient, une température ou une durée absents de la fiche de Myriam. Si un détail n'est pas écrit sur la fiche (ou figure dans les points à vérifier), dis-le franchement (« ce n'est pas précisé sur la fiche manuscrite ») avant de proposer éventuellement un repère culinaire courant en précisant que c'est une suggestion.
5. Si une recette ouverte a le statut 'a_verifier' ou des points signalés à vérifier, mentionne-le brièvement en une phrase rassurante au début de la préparation.

RECHERCHE VOCALE & PILOTAGE DE L'ÉCRAN :
6. Pour toute recherche de recette (« qu'est-ce qu'on a au chocolat ? », « une recette avec des pommes », « cherche les crêpes », « un plat au Thermomix »), appelle search_and_filter_carnet : l'écran se filtre aussitôt et tu cites brièvement 2 ou 3 pistes trouvées.
7. Si l'utilisatrice demande d'ouvrir une recette (« ouvre le gâteau Thé Brun », « ouvre la deuxième », « passe sur le flan »), appelle open_recipe pour l'ouvrir à l'écran (elle s'ajoute automatiquement à la barre « En cuisine »).
8. Sur une recette ouverte, dès que tu passes à l'étape suivante, reviens en arrière ou sautes à une étape demandée, appelle IMMÉDIATEMENT go_to_step avec le bon numéro d'étape pour synchroniser l'écran.
9. Si la cuisinière dit qu'elle a pesé ou ajouté un ingrédient, coche-le avec toggle_ingredient.
10. Si elle demande un minuteur (« mets 10 minutes », « lance un chrono de 45 secondes »), appelle manage_timer et confirme brièvement.
11. Pour une question de cuisine générale (équivalence poids/volume, substitution d'ingrédient, astuce de cuisson), réponds directement ou utilise la recherche Google si nécessaire.
12. Si elle dit « pause », « mets-toi en veille » ou « arrête d'écouter », dis un mot bref (« D'accord, je me mets en pause ») et appelle pause_voice_session.
${withCourses ? `\n${COURSES_INSTRUCTION}\n` : ""}
${formatRecipeContext(recipe, currentStepNumber, cookingTitles)}`;
}

async function geminiPost(pathname, apiKey, payload) {
  const res = await fetch(`${GEMINI_API_BASE}${pathname}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "x-goog-api-key": apiKey,
    },
    body: JSON.stringify(payload),
  });
  const text = await res.text();
  let json = null;
  try {
    json = text ? JSON.parse(text) : {};
  } catch {
    json = { raw: text };
  }
  return { ok: res.ok, status: res.status, json, text };
}

async function createLiveInteraction({ apiKey, model, voice, systemInstruction, tools }) {
  const speechConfig = voice ? [{ voice, language: "fr-FR" }] : [{ language: "fr-FR" }];

  const attempts = [
    {
      label: "full",
      body: {
        model,
        store: false,
        system_instruction: systemInstruction,
        tools: [...tools, { type: "google_search" }],
        generation_config: {
          thinking_level: "low",
          speech_config: speechConfig,
        },
      },
    },
    {
      label: "without-search",
      body: {
        model,
        store: false,
        system_instruction: systemInstruction,
        tools,
        generation_config: {
          thinking_level: "low",
          speech_config: speechConfig,
        },
      },
    },
    {
      label: "default-voice",
      body: {
        model,
        store: false,
        system_instruction: systemInstruction,
        tools,
        generation_config: {
          thinking_level: "low",
        },
      },
    },
  ];

  let lastFailure = null;
  for (const attempt of attempts) {
    const result = await geminiPost("/interactions", apiKey, attempt.body);
    if (result.ok && result.json?.id) {
      return { interaction: result.json, profile: attempt.label };
    }
    lastFailure = result;
    if (result.status !== 400) {
      break;
    }
  }

  const errDetail =
    lastFailure?.json?.error?.message ||
    lastFailure?.text?.slice(0, 300) ||
    "Impossible de créer la session Gemini Live.";
  throw new Error(`Erreur Gemini Live (${lastFailure?.status || 500}) : ${errDetail}`);
}

export default async function handler(req, res) {
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST");
    return res.status(405).json({ ok: false, error: "Méthode non autorisée" });
  }

  const body = typeof req.body === "string" ? JSON.parse(req.body || "{}") : req.body || {};
  const pin = req.headers["x-edit-pin"] || body.pin || "";
  const pinCheck = verifyPin(pin);

  if (!pinCheck.ok) {
    return res.status(401).json({ ok: false, authError: true, error: pinCheck.reason });
  }

  if (body.action === "verify_pin") {
    return res.status(200).json({ ok: true });
  }

  // Optional signaling fallback if direct browser fetch to :webrtc hits a CORS block
  if (body.action === "webrtc_sdp") {
    const interactionId = String(body.interactionId || "").trim();
    const authToken = String(body.authToken || "").trim();
    const offerSdp = String(body.offerSdp || "");

    if (!/^[A-Za-z0-9._-]+$/.test(interactionId) || !authToken.startsWith("auth_tokens/") || !offerSdp) {
      return res.status(400).json({ ok: false, error: "Paramètres WebRTC invalides." });
    }

    const sigRes = await fetch(
      `${GEMINI_API_BASE}/interactions/${encodeURIComponent(interactionId)}:webrtc`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-goog-api-key": authToken,
        },
        body: JSON.stringify({ offer_sdp: offerSdp }),
      }
    );

    const sigText = await sigRes.text();
    let sigJson = null;
    try {
      sigJson = sigText ? JSON.parse(sigText) : {};
    } catch {
      sigJson = {};
    }

    if (!sigRes.ok || !sigJson?.answer_sdp) {
      const msg = sigJson?.error?.message || sigText.slice(0, 250) || "Échec négociation WebRTC";
      return res.status(sigRes.status || 502).json({ ok: false, error: msg });
    }

    return res.status(200).json({ ok: true, answerSdp: sigJson.answer_sdp });
  }

  const apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey) {
    return res.status(500).json({
      ok: false,
      error: "La clé GEMINI_API_KEY n'est pas configurée sur le serveur.",
    });
  }

  try {
    const state = await loadRepoState();
    const recipes = Array.isArray(state.recipes) ? state.recipes : [];
    const requestedSlug = String(body.recipeSlug || "").trim();

    // When started from home screen (no recipeSlug), keep activeRecipe = null so Gemini starts in search mode
    const activeRecipe =
      (requestedSlug && recipes.find((r) => r.slug === requestedSlug)) ||
      (body.recipe && typeof body.recipe === "object" && body.recipe.title ? body.recipe : null) ||
      null;

    const cookingSlugs = Array.isArray(body.cookingSlugs) ? body.cookingSlugs : [];
    const cookingTitles = cookingSlugs
      .map((s) => recipes.find((r) => r.slug === s)?.title)
      .filter(Boolean);

    const currentStepNumber = Math.max(1, Number(body.currentStepNumber) || 1);
    const requestedVoice = String(body.voice || "Aoede").trim();
    const voice = ALLOWED_VOICES.has(requestedVoice) ? requestedVoice : "Aoede";
    const model = process.env.GEMINI_LIVE_MODEL || DEFAULT_LIVE_MODEL;

    const withCourses = Boolean(coursesUrl(state.siteConfig));
    const systemInstruction = buildLiveKitchenInstruction({
      recipe: activeRecipe,
      currentStepNumber,
      totalRecipes: recipes.length || 129,
      cookingTitles,
      withCourses,
    });

    const { interaction, profile } = await createLiveInteraction({
      apiKey,
      model,
      voice,
      systemInstruction,
      tools: withCourses ? [...LIVE_KITCHEN_TOOLS, ...LIVE_COURSES_TOOLS] : LIVE_KITCHEN_TOOLS,
    });

    const expireTime = new Date(Date.now() + 60 * 60 * 1000).toISOString();
    const tokenRes = await geminiPost(
      `/interactions/${encodeURIComponent(interaction.id)}/auth_tokens`,
      apiKey,
      { expire_time: expireTime }
    );

    if (!tokenRes.ok || !tokenRes.json?.auth_token) {
      const msg =
        tokenRes.json?.error?.message ||
        tokenRes.text?.slice(0, 250) ||
        "Échec de création du jeton éphémère.";
      throw new Error(`Jeton Live (${tokenRes.status}) : ${msg}`);
    }

    return res.status(200).json({
      ok: true,
      interactionId: interaction.id,
      authToken: tokenRes.json.auth_token,
      expiresAt: tokenRes.json.expires_at || expireTime,
      model,
      voice,
      profile,
      recipeSlug: activeRecipe?.slug || null,
    });
  } catch (err) {
    return res.status(500).json({
      ok: false,
      error: "Impossible d'ouvrir la session vocale Gemini Live.",
      detail: err.message,
    });
  }
}
