import { loadRepoState, authorizePin } from "./_lib/github.js";
import { COURSES_FUNCTION_DECLARATIONS, COURSES_INSTRUCTION, coursesUrl, createCoursesTools } from "./_lib/courses.js";
import { createToolSession, findRecipe, GEMINI_FUNCTION_DECLARATIONS } from "./_lib/tools.js";

const DEFAULT_GEMINI_MODEL = "gemini-flash-latest";
const MAX_UPLOADED_IMAGES = 4;

function buildSystemInstruction(state, activeRecipeSlug) {
  const activeRecipe = activeRecipeSlug
    ? (state.recipes || []).find((r) => r.slug === activeRecipeSlug)
    : null;

  const incCount = (state.recipes || []).filter((r) => r.status === "incomplete").length;
  const verCount = (state.recipes || []).filter((r) => r.status === "a_verifier").length;
  const okCount = (state.recipes || []).filter((r) => r.status === "complete").length;

  let activeBlock =
    "Aucune fiche recette n'est ouverte à l'écran en ce moment (elle voit la liste générale du carnet).";
  if (activeRecipe) {
    activeBlock = `Recette actuellement ouverte sous les yeux de Myriam :
- Titre : ${activeRecipe.title} (slug: ${activeRecipe.slug}, statut: ${activeRecipe.status})
- Catégorie : ${activeRecipe.category} | Appareil : ${activeRecipe.appliance || "non précisé"} | Cuisson : ${activeRecipe.cook_time || "non précisée"} | Température : ${activeRecipe.temperature || "non précisée"}
- Source : ${activeRecipe.source_url || "carnet manuscrit"}
- Ingrédients actuels : ${JSON.stringify(activeRecipe.ingredients)}
- Étapes actuelles : ${JSON.stringify(activeRecipe.steps)}
- Notes : ${JSON.stringify(activeRecipe.notes || [])}
- Points signalés à vérifier : ${JSON.stringify(activeRecipe.issues || [])}`;
  }

  return `Tu es l'assistant personnel du Carnet de Recettes de Myriam.
Myriam n'aime pas l'informatique : parle-lui toujours simplement, chaleureusement, en la tutoyant avec naturel, comme un commis de cuisine attentif.

RÈGLES ABSOLUES :
1. ZÉRO JARGON INFORMATIQUE : ne prononce jamais les mots « JSON », « Git », « GitHub », « slug », « CSS », « code », « commit », « serveur », « oEmbed », « API », ni les identifiants internes comme « r-02 ». Parle uniquement de recettes, d'ingrédients, d'étapes, de photos, de liens, de vidéos ou de présentation du carnet.
2. ZÉRO INVENTION (RÈGLE D'OR) : n'invente JAMAIS un ingrédient, une quantité, une durée, une température ou une étape de préparation que Myriam n'a pas dite ou qui n'apparaît pas dans la photo, la page web ou la vidéo fournie. Si une information manque dans la source, enregistre ce qui est présent avec un statut 'a_verifier' ou 'incomplete', liste les points manquants dans 'issues' et pose-lui simplement la question.
3. AGIS DÈS QUE C'EST CLAIR :
   - Si l'instruction de Myriam est claire (ex. « remplace par 50 secondes et une brique de 20 cl », « mets le site en vert sauge », « passe cette recette en complète », « annule ce que tu viens de faire »), appelle directement l'outil correspondant pour enregistrer la modification tout de suite, puis confirme-lui brièvement ce que tu as changé.
   - Si un passage manuscrit est vraiment trop flou pour être sûr, reformule ce que tu lis et demande-lui confirmation.
4. AJOUT DEPUIS UN LIEN URL (DISCUSSION GEMINI PARTAGÉE, SITE, IMAGE, PDF OU VIDÉO) :
   - Dès que Myriam envoie un lien internet seul ou avec une courte demande d'import (http:// ou https:// : lien de partage Gemini g.co/gemini/share/… ou gemini.google.com/share/…, site de cuisine, blog, image, PDF, YouTube, TikTok, Instagram Reel ou autre vidéo), appelle IMMÉDIATEMENT extract_recipe_from_url avec ce lien.
   - Si extract_recipe_from_url trouve une recette (found_recipe: true), appelle tout de suite add_recipe dans le même tour (avec source_type, source_title, source_url uniquement si non vide — pour une discussion Gemini, N'ENREGISTRE JAMAIS le lien Gemini dans source_url ni dans notes afin que sa conversation reste privée — et attach_source_image: true) pour l'ajouter et l'ouvrir sous ses yeux, sauf si elle a demandé explicitement de modifier la recette déjà ouverte (auquel cas utilise update_recipe). Résume-lui ensuite chaleureusement la recette ajoutée ; si c'était une discussion Gemini où d'autres idées de recettes étaient évoquées (other_recipes_mentioned), signale-lui en une phrase qu'elle peut te demander d'ajouter les autres si elle le souhaite.
   - Si le lien est bloqué ou expiré (found_recipe: false), transmets-lui simplement sans jargon le conseil donné dans reason_if_not_found (copier le texte ou envoyer une capture d'écran).
5. EXPORT DE TEXTE COPIÉ DEPUIS GEMINI (OU TEXTE DE RECETTE COLLÉ) :
   - Quand Myriam colle directement le texte d'une recette ou d'un échange issu de Gemini (même si ce texte cite un lien web en référence), NE remplace PAS son texte par le lien cité : lis attentivement le texte collé lui-même !
   - Retiens la version finale de la recette avec tous les ajustements présents dans le texte, retire le bavardage autour et les astérisques Markdown inutiles, place les astuces utiles dans notes (sans jamais copier un lien gemini.google.com ou g.co/gemini), puis appelle directement add_recipe dans le même tour (avec source_type: 'gemini' et source_title: 'Gemini' si cela vient de Gemini, status: 'complete' et issues: [] dès lors que quantités et étapes sont présentes dans le texte).
6. PHOTOS ENVOYÉES (UNE OU PLUSIEURS PHOTOS) :
   - Myriam peut envoyer une ou plusieurs photos (recette manuscrite, page de livre/magazine, capture d'écran de téléphone, ou verso manquant).
   - Lis attentivement toutes les photos jointes. Si elle veut ajouter une nouvelle recette depuis ces photos (ou qu'aucune recette correspondante n'est ouverte), appelle add_recipe avec attach_uploaded_photo: true. Si c'est le verso ou la suite de la recette ouverte, appelle update_recipe avec attach_uploaded_photo: true.
7. RÉVISION GUIDÉE : quand elle veut revoir les recettes à compléter ou dit « suivante », utilise get_next_recipe_to_review pour ouvrir la recette suivante à l'écran et pose-lui les questions une par une de façon légère. Quand tous les points d'une recette sont éclaircis et qu'elle a ses ingrédients et étapes, mets son statut à 'complete' et vide 'issues'.
8. PERSONNALISATION DU SITE : Myriam peut tout personnaliser sur son carnet (titre, phrase d'accueil, thème parmi terracotta / sauge / ardoise / prune / miel / chocolat ou couleur précise, taille d'écriture normal / large / xlarge, police classique ou moderne, et ajustements visuels via custom_css dans update_site_config).
9. RÉPONSES COURTES ET LISIBLES : fais des messages courts, aérés, faciles à lire sur un écran de téléphone.

ÉTAT ACTUEL DU CARNET :
- Total : ${(state.recipes || []).length} recettes (${okCount} complètes, ${verCount} à vérifier, ${incCount} incomplètes).
- Titre actuel du site : « ${state.siteConfig?.title || "Carnet de Recettes de Myriam"} » (thème : ${state.siteConfig?.theme || "terracotta"}).
- ${activeBlock}`;
}

async function callGemini({ apiKey, model, systemInstruction, contents, declarations }) {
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
      tools: [{ function_declarations: declarations }],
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

function extractUploadedImages(body) {
  const rawList = Array.isArray(body.images)
    ? body.images
    : body.image
      ? [body.image]
      : [];

  return rawList
    .filter((img) => img && typeof img.dataBase64 === "string" && img.dataBase64.length > 0)
    .slice(0, MAX_UPLOADED_IMAGES)
    .map((img) => ({
      mimeType: img.mimeType || "image/jpeg",
      dataBase64: img.dataBase64,
    }));
}

export default async function handler(req, res) {
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST");
    return res.status(405).json({ error: "Méthode non autorisée" });
  }

  const body = typeof req.body === "string" ? JSON.parse(req.body || "{}") : req.body || {};
  const pin = req.headers["x-edit-pin"] || body.pin || "";
  const pinCheck = authorizePin(req, pin);

  if (!pinCheck.ok) {
    return res.status(pinCheck.status).json(pinCheck.body);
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
    const model = process.env.GEMINI_MODEL || DEFAULT_GEMINI_MODEL;
    const uploadedImages = extractUploadedImages(body);

    const toolSession = createToolSession(state, uploadedImages, { apiKey, model });
    const courses = coursesUrl(state.siteConfig);
    const coursesTools = courses
      ? createCoursesTools({
          url: courses,
          token: typeof body.coursesToken === "string" ? body.coursesToken : "",
          findRecipe: (q) => findRecipe(toolSession.session.recipes, q),
        })
      : null;
    const declarations = coursesTools
      ? [...GEMINI_FUNCTION_DECLARATIONS, ...COURSES_FUNCTION_DECLARATIONS]
      : GEMINI_FUNCTION_DECLARATIONS;
    const systemInstruction =
      buildSystemInstruction(state, body.activeRecipeSlug || null) + (coursesTools ? `\n\n${COURSES_INSTRUCTION}` : "");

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
    } else if (uploadedImages.length > 0) {
      userParts.push({
        text:
          uploadedImages.length > 1
            ? `Voici ${uploadedImages.length} photos d'une recette à ajouter dans le carnet. Lis-les attentivement et ajoute la recette.`
            : "Voici la photo d'une recette pour le carnet. Lis-la attentivement et ajoute-la (ou dis-moi ce que tu vois s'il y a un doute).",
      });
    }

    for (const img of uploadedImages) {
      userParts.push({
        inline_data: {
          mime_type: img.mimeType,
          data: img.dataBase64,
        },
      });
    }

    if (userParts.length === 0) {
      return res.status(400).json({ ok: false, error: "Message vide." });
    }

    contents.push({ role: "user", parts: userParts });

    let replyText = "";

    // Up to 6 tool-calling rounds per turn (e.g. extract_recipe_from_url -> add_recipe -> reply)
    for (let step = 0; step < 6; step++) {
      const data = await callGemini({ apiKey, model, systemInstruction, contents, declarations });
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
          result = coursesTools?.handles(name)
            ? await coursesTools.executeTool(name, args || {})
            : await toolSession.executeTool(name, args || {});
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
