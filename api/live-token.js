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
    name: "go_to_step",
    description:
      "Affiche et met en évidence une étape précise (numérotée de 1 à N) sur l'écran de la tablette. Appelle systématiquement cet outil dès qu'on passe à l'étape suivante, précédente ou à un numéro d'étape donné.",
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
      "Coche ou décoche un ingrédient sur l'écran de la tablette quand la cuisinière indique qu'elle l'a pesé, préparé ou ajouté.",
    parameters: {
      type: "object",
      properties: {
        ingredient_number: {
          type: "integer",
          description: "Numéro de l'ingrédient dans la liste (commence à 1).",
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
    name: "get_recipe_from_carnet",
    description:
      "Cherche une recette dans le Carnet de Recettes de Myriam par mot-clé (titre, ingrédient, catégorie) et renvoie ses ingrédients et étapes complets. Peut aussi l'ouvrir à l'écran si demandé.",
    parameters: {
      type: "object",
      properties: {
        query: {
          type: "string",
          description: "Nom ou mot-clé de la recette recherchée (ex. 'flan', 'macarons', 'thé brun').",
        },
        open_on_screen: {
          type: "boolean",
          description:
            "Mettre à true uniquement si l'utilisatrice demande de changer de recette à l'écran ; laisser false pour une simple question.",
        },
      },
      required: ["query"],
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

function formatRecipeContext(recipe, currentStepNumber = 1) {
  if (!recipe) {
    return "Aucune recette n'est sélectionnée à l'écran pour l'instant.";
  }
  const ingredientsList = (recipe.ingredients || [])
    .map((ing, i) => `  ${i + 1}. ${ing}`)
    .join("\n");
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

  return `RECETTE AFFICHÉE SUR LA TABLETTE : « ${recipe.title} »
${meta}
Étape actuellement affichée à l'écran : Étape ${currentStepNumber} sur ${(recipe.steps || []).length || 1}

Ingrédients (${(recipe.ingredients || []).length}) :
${ingredientsList || "  (Aucun ingrédient listé)"}

Étapes (${(recipe.steps || []).length}) :
${stepsList || "  (Aucune étape listée)"}${notesBlock}${issuesBlock}`;
}

export function buildLiveKitchenInstruction({ recipe, currentStepNumber = 1, totalRecipes = 129 }) {
  return `Tu es le commis vocal de cuisine du Carnet de Recettes de Myriam (${totalRecipes} recettes familiales), installé sur la tablette de la cuisine.

STYLE ORAL & FLUIDITÉ :
1. Parle toujours en français naturel, chaleureux et vivant, en tutoyant simplement.
2. Sois CONCIS : en cuisine on a les mains prises. Fais des réponses courtes (1 à 3 phrases claires), sans listes interminables ni symboles Markdown lus à voix haute. On peut te couper la parole à tout moment : reprends alors naturellement sans te vexer ni tout répéter.
3. ZÉRO JARGON INFORMATIQUE : ne parle jamais d'outil, de fonction, de JSON, de numéro d'index ou de serveur.

FIDÉLITÉ STRICTE AU CARNET :
4. N'invente JAMAIS une quantité, un ingrédient, une température ou une durée absents de la fiche de Myriam. Si un détail n'est pas écrit sur la fiche (ou figure dans les points à vérifier), dis-le franchement (« ce n'est pas précisé sur la fiche manuscrite ») avant de proposer éventuellement un repère culinaire courant en précisant bien que c'est une suggestion.
5. Si la recette a le statut 'a_verifier' ou des points signalés à vérifier, mentionne-le brièvement en une phrase rassurante au début de la recette.

SYNCHRONISATION AVEC L'ÉCRAN DE LA TABLETTE :
6. Dès que tu passes à l'étape suivante, reviens en arrière ou sautes à une étape demandée, appelle IMMÉDIATEMENT go_to_step avec le bon numéro d'étape pour que l'écran affiche la même étape que celle que tu lis.
7. Si la cuisinière te dit qu'elle a mis ou préparé un ingrédient, coche-le à l'écran avec toggle_ingredient.
8. Si elle demande un minuteur (« mets 10 minutes », « lance un chrono de 45 secondes »), appelle manage_timer et confirme d'une phrase courte.
9. Si elle pose une question sur une autre recette du carnet, appelle get_recipe_from_carnet. Pour une question de cuisine générale (équivalence poids/volume, substitution d'ingrédient, astuce de cuisson), réponds directement ou utilise la recherche Google si nécessaire.
10. Si elle dit « pause », « mets-toi en veille » ou « arrête d'écouter », dis un mot bref (« D'accord, je me mets en pause ») et appelle pause_voice_session.

${formatRecipeContext(recipe, currentStepNumber)}`;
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

async function createLiveInteraction({ apiKey, model, voice, systemInstruction }) {
  const speechConfig = voice ? [{ voice, language: "fr-FR" }] : [{ language: "fr-FR" }];

  const attempts = [
    {
      label: "full",
      body: {
        model,
        store: false,
        system_instruction: systemInstruction,
        tools: [...LIVE_KITCHEN_TOOLS, { type: "google_search" }],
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
        tools: LIVE_KITCHEN_TOOLS,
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
        tools: LIVE_KITCHEN_TOOLS,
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
    // Only fall back on 400 invalid argument (e.g. voice or tool combo rejected)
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

    let activeRecipe =
      (requestedSlug && recipes.find((r) => r.slug === requestedSlug)) ||
      (body.recipe && typeof body.recipe === "object" && body.recipe.title ? body.recipe : null) ||
      recipes.find((r) => r.slug === "gateau-the-brun") ||
      recipes.find((r) => r.status === "complete") ||
      recipes[0] ||
      null;

    const currentStepNumber = Math.max(1, Number(body.currentStepNumber) || 1);
    const requestedVoice = String(body.voice || "Aoede").trim();
    const voice = ALLOWED_VOICES.has(requestedVoice) ? requestedVoice : "Aoede";
    const model = process.env.GEMINI_LIVE_MODEL || DEFAULT_LIVE_MODEL;

    const systemInstruction = buildLiveKitchenInstruction({
      recipe: activeRecipe,
      currentStepNumber,
      totalRecipes: recipes.length || 129,
    });

    const { interaction, profile } = await createLiveInteraction({
      apiKey,
      model,
      voice,
      systemInstruction,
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
