import { loadRepoState, verifyPin } from "./_lib/github.js";
import { createToolSession, GEMINI_FUNCTION_DECLARATIONS } from "./_lib/tools.js";

const DEFAULT_GEMINI_MODEL = "gemini-flash-latest";

function buildSystemInstruction(state, activeRecipeSlug) {
  const activeRecipe = activeRecipeSlug
    ? (state.recipes || []).find((r) => r.slug === activeRecipeSlug)
    : null;

  const incCount = (state.recipes || []).filter((r) => r.status === "incomplete").length;
  const verCount = (state.recipes || []).filter((r) => r.status === "a_verifier").length;
  const okCount = (state.recipes || []).filter((r) => r.status === "complete").length;

  let activeBlock = "Aucune fiche recette n'est ouverte à l'écran en ce moment (elle voit la liste générale du carnet).";
  if (activeRecipe) {
    activeBlock = `Recette actuellement ouverte sous les yeux de Myriam :
- Titre : ${activeRecipe.title} (slug: ${activeRecipe.slug}, statut: ${activeRecipe.status})
- Catégorie : ${activeRecipe.category} | Appareil : ${activeRecipe.appliance || "non précisé"} | Cuisson : ${activeRecipe.cook_time || "non précisée"} | Température : ${activeRecipe.temperature || "non précisée"}
- Ingrédients actuels : ${JSON.stringify(activeRecipe.ingredients)}
- Étapes actuelles : ${JSON.stringify(activeRecipe.steps)}
- Notes : ${JSON.stringify(activeRecipe.notes || [])}
- Points signalés à vérifier : ${JSON.stringify(activeRecipe.issues || [])}`;
  }

  return `Tu es l'assistant personnel du Carnet de Recettes de Myriam.
Myriam n'aime pas l'informatique : parle-lui toujours simplement, chaleureusement, en la tutoyant avec naturel, comme un commis de cuisine attentif.

RÈGLES ABSOLUES :
1. ZÉRO JARGON INFORMATIQUE : ne prononce jamais les mots « JSON », « Git », « GitHub », « slug », « CSS », « code », « commit », « serveur », ni les identifiants internes comme « r-02 ». Parle uniquement de recettes, d'ingrédients, d'étapes, de couleurs ou de présentation du carnet.
2. ZÉRO INVENTION (RÈGLE D'OR) : n'invente JAMAIS un ingrédient, une quantité, une durée, une température ou une étape de préparation que Myriam n'a pas dite ou qui n'est pas lisible sur une photo qu'elle envoie. Si une information manque encore, pose-lui simplement la question.
3. AGIS DÈS QUE C'EST CLAIR :
   - Si l'instruction de Myriam est claire (ex. « remplace par 50 secondes et une brique de 20 cl », « mets le site en vert sauge », « passe cette recette en complète », « annule ce que tu viens de faire »), appelle directement l'outil correspondant pour enregistrer la modification tout de suite, puis confirme-lui brièvement ce que tu as changé.
   - Si ce qu'elle dit est ambigu ou qu'elle envoie une photo difficile à lire sur un passage précis, reformule ce que tu as compris et demande-lui confirmation avant d'enregistrer.
4. RÉVISION GUIDÉE : quand elle veut revoir les recettes à compléter ou dit « suivante », utilise get_next_recipe_to_review pour ouvrir la recette suivante à l'écran et pose-lui les questions une par une de façon légère et agréable. Quand tous les points d'une recette sont éclaircis et qu'elle a ses ingrédients et étapes, mets son statut à 'complete' et vide 'issues'.
5. PHOTOS ENVOYÉES : si Myriam joint une photo d'une recette manuscrite ou d'un verso manquant, lis attentivement son écriture manuscrite. Si elle veut l'ajouter à la recette, mets attach_uploaded_photo: true lors de l'appel à update_recipe ou add_recipe.
6. PERSONNALISATION DU SITE : Myriam a le droit de tout personnaliser sur son carnet (titre, phrase d'accueil, thème de couleurs parmi terracotta / sauge / ardoise / prune / miel / chocolat ou couleur précise, taille d'écriture normal / large / xlarge, police classique ou moderne, et même des ajustements visuels libres via custom_css dans update_site_config).
7. RÉPONSES COURTES ET LISIBLES : fais des messages courts, aérés, faciles à lire sur un écran de téléphone.

ÉTAT ACTUEL DU CARNET :
- Total : ${(state.recipes || []).length} recettes (${okCount} complètes, ${verCount} à vérifier, ${incCount} incomplètes).
- Titre actuel du site : « ${state.siteConfig?.title || "Carnet de Recettes de Myriam"} » (thème : ${state.siteConfig?.theme || "terracotta"}).
- ${activeBlock}`;
}

async function callGemini({ apiKey, model, systemInstruction, contents }) {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(
    model
  )}:generateContent?key=${encodeURIComponent(apiKey)}`;

  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      system_instruction: {
        parts: [{ text: systemInstruction }],
      },
      contents,
      tools: [{ function_declarations: GEMINI_FUNCTION_DECLARATIONS }],
      generationConfig: {
        temperature: 0.25,
      },
    }),
  });

  if (!res.ok) {
    const errBody = await res.text();
    throw new Error(`Erreur Gemini (${res.status}) : ${errBody.slice(0, 300)}`);
  }
  return res.json();
}

export default async function handler(req, res) {
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST");
    return res.status(405).json({ error: "Méthode non autorisée" });
  }

  const body = typeof req.body === "string" ? JSON.parse(req.body || "{}") : req.body || {};
  const pin = req.headers["x-edit-pin"] || body.pin || "";
  const pinCheck = verifyPin(pin);

  if (!pinCheck.ok) {
    return res.status(401).json({ ok: false, authError: true, error: pinCheck.reason });
  }

  // Quick PIN verification handshake from the UI
  if (body.action === "verify_pin") {
    return res.status(200).json({ ok: true });
  }

  // Direct one-tap undo button support without needing a Gemini roundtrip
  if (body.action === "undo") {
    try {
      const initialState = await loadRepoState();
      const toolSession = createToolSession(initialState, null);
      const undoRes = await toolSession.executeTool("revert_last_change", {});
      if (!undoRes.reverted) {
        return res.status(200).json({
          ok: true,
          updated: false,
          reply: undoRes.reason || "Aucune modification récente à annuler.",
          canUndo: initialState.canUndo,
        });
      }
      const commitInfo = await toolSession.flushCommitIfNeeded();
      return res.status(200).json({
        ok: true,
        updated: true,
        reply: `C'est annulé ! Je suis revenu à la version d'avant (« ${undoRes.undone_message} »).`,
        recipes: toolSession.session.recipes,
        siteConfig: toolSession.session.siteConfig,
        canUndo: commitInfo.canUndo,
        commitSha: commitInfo.commitSha,
      });
    } catch (err) {
      return res.status(500).json({ ok: false, error: err.message });
    }
  }

  const apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey) {
    return res.status(500).json({
      ok: false,
      error: "La clé GEMINI_API_KEY n'est pas encore configurée dans Vercel.",
    });
  }

  try {
    const state = await loadRepoState();
    const uploadedImage =
      body.image && body.image.dataBase64
        ? {
            mimeType: body.image.mimeType || "image/jpeg",
            dataBase64: body.image.dataBase64,
          }
        : null;

    const toolSession = createToolSession(state, uploadedImage);
    const systemInstruction = buildSystemInstruction(state, body.activeRecipeSlug || null);

    // Convert UI message history (last 16 messages max) to Gemini contents format
    const rawHistory = Array.isArray(body.history) ? body.history.slice(-16) : [];
    const contents = rawHistory
      .filter((m) => m && (m.text || m.hasImage))
      .map((m) => ({
        role: m.role === "assistant" ? "model" : "user",
        parts: [{ text: String(m.text || "(Photo envoyée)") }],
      }));

    // Current user turn
    const userParts = [];
    if (body.message && String(body.message).trim()) {
      userParts.push({ text: String(body.message).trim() });
    } else if (uploadedImage) {
      userParts.push({ text: "Voici une photo pour le carnet de recettes. Peux-tu la lire et me dire ce que tu vois ?" });
    }
    if (uploadedImage) {
      userParts.push({
        inline_data: {
          mime_type: uploadedImage.mimeType,
          data: uploadedImage.dataBase64,
        },
      });
    }

    if (userParts.length === 0) {
      return res.status(400).json({ ok: false, error: "Message vide." });
    }

    contents.push({ role: "user", parts: userParts });

    const model = process.env.GEMINI_MODEL || DEFAULT_GEMINI_MODEL;
    let replyText = "";

    // Up to 5 tool-calling rounds per turn
    for (let step = 0; step < 5; step++) {
      const data = await callGemini({ apiKey, model, systemInstruction, contents });
      const candidate = data.candidates?.[0];
      const modelContent = candidate?.content;
      if (!modelContent || !Array.isArray(modelContent.parts)) {
        break;
      }

      contents.push(modelContent);

      const fnCalls = modelContent.parts.filter((p) => p.functionCall);
      if (fnCalls.length === 0) {
        replyText = modelContent.parts
          .map((p) => p.text || "")
          .join("")
          .trim();
        break;
      }

      const fnResponseParts = [];
      for (const part of fnCalls) {
        const { name, args } = part.functionCall;
        let result;
        try {
          result = await toolSession.executeTool(name, args || {});
        } catch (toolErr) {
          result = { error: toolErr.message };
        }
        fnResponseParts.push({
          functionResponse: {
            name,
            response: result,
          },
        });
      }

      contents.push({
        role: "user",
        parts: fnResponseParts,
      });
    }

    const commitResult = await toolSession.flushCommitIfNeeded();

    if (!replyText) {
      replyText = commitResult.updated
        ? "C'est enregistré ! Ton carnet est à jour."
        : "Je n'ai pas bien compris, peux-tu me le redire autrement ?";
    }

    return res.status(200).json({
      ok: true,
      reply: replyText,
      updated: commitResult.updated,
      summary: commitResult.summary || null,
      commitSha: commitResult.commitSha || state.headSha,
      canUndo: commitResult.updated ? commitResult.canUndo : state.canUndo,
      focusRecipeSlug: toolSession.session.focusRecipeSlug,
      recipes: commitResult.updated ? toolSession.session.recipes : undefined,
      siteConfig: commitResult.updated ? toolSession.session.siteConfig : undefined,
    });
  } catch (err) {
    return res.status(500).json({
      ok: false,
      error: "Oups, un petit souci technique est survenu. Réessaie dans quelques secondes.",
      detail: err.message,
    });
  }
}
