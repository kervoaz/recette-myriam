/**
 * Pont vers le service séparé « liste-courses » (ADR-015).
 * Le jeton vient de l'appareil de la personne : c'est lui qui désigne son foyer.
 * Volontairement absent de /api/mcp, où personne n'est identifié.
 */
export const COURSES_FUNCTION_DECLARATIONS = [
  {
    name: "add_recipe_to_shopping_list",
    description:
      "Ajoute tous les ingrédients d'une recette du carnet à la liste de courses courante du foyer. À utiliser pour « ajoute à la liste de courses les ingrédients de la recette X ».",
    parameters: {
      type: "OBJECT",
      properties: {
        slug_or_title: { type: "STRING", description: "Titre ou identifiant de la recette (celle ouverte à l'écran si elle dit « cette recette »)." },
        add_again: { type: "BOOLEAN", description: "true seulement si elle confirme vouloir les ajouter une seconde fois." },
      },
      required: ["slug_or_title"],
    },
  },
  {
    name: "add_shopping_items",
    description: "Ajoute des articles libres à la liste de courses courante du foyer (ex. « du lait et 6 œufs »).",
    parameters: {
      type: "OBJECT",
      properties: {
        items: { type: "ARRAY", items: { type: "STRING" }, description: "Un article par élément, avec sa quantité si elle est donnée." },
      },
      required: ["items"],
    },
  },
  {
    name: "get_shopping_list",
    description: "Lit la liste de courses courante du foyer : ce qui reste à acheter et ce qui est déjà dans le chariot.",
    parameters: { type: "OBJECT", properties: {} },
  },
];

export const COURSES_INSTRUCTION = `LISTE DE COURSES :
- La liste de courses est commune au foyer. Pour y ajouter une recette, appelle add_recipe_to_shopping_list ; pour des articles isolés, add_shopping_items ; pour savoir ce qu'il reste à acheter, get_shopping_list.
- Ne dis jamais qu'un article est ajouté sans avoir reçu ok: true. Si already_added est true, dis que la recette est déjà dans la liste et demande s'il faut l'ajouter une seconde fois.
- Pour cocher, retirer un article ou terminer les courses, renvoie vers l'application de courses.`;

export function coursesUrl(siteConfig) {
  const url = String(siteConfig?.courses_url || "").trim().replace(/\/+$/, "");
  return /^https:\/\/[^/]+$/.test(url) || /^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(url) ? url : "";
}

export function createCoursesTools({ url, token, findRecipe }) {
  async function call(path, body) {
    if (!token) {
      return { ok: false, error: "Le carnet n'est pas relié à la liste de courses sur cet appareil. Il faut ouvrir une recette, toucher « Ajouter aux courses » et suivre les indications." };
    }
    try {
      const res = await fetch(`${url}/api/${path}`, {
        method: body ? "POST" : "GET",
        headers: { Authorization: `Bearer ${token}`, ...(body && { "Content-Type": "application/json" }) },
        body: body && JSON.stringify(body),
        signal: AbortSignal.timeout(10000),
      });
      return await res.json();
    } catch {
      return { ok: false, error: "La liste de courses ne répond pas pour le moment. Rien n'est confirmé." };
    }
  }

  return {
    handles: (name) => COURSES_FUNCTION_DECLARATIONS.some((d) => d.name === name),
    async executeTool(name, args = {}) {
      if (name === "add_recipe_to_shopping_list") {
        const recipe = findRecipe(args.slug_or_title);
        if (!recipe) return { ok: false, error: "Recette introuvable dans le carnet." };
        const items = shoppingItems(recipe);
        if (!items.length) return { ok: false, error: "Cette fiche n'a aucun ingrédient." };
        const out = await call("items", {
          action: "add",
          items,
          recipe: { slug: recipe.slug, title: recipe.title },
          force: args.add_again === true,
        });
        return { ...out, recipe: recipe.title };
      }
      if (name === "add_shopping_items") {
        const items = (Array.isArray(args.items) ? args.items : []).map((label) => ({ label: String(label) }));
        return call("items", { action: "add", items });
      }
      const out = await call("list");
      if (!out.ok) return out;
      return {
        ok: true,
        a_acheter: out.items.filter((i) => !i.checked).map((i) => i.label),
        dans_le_chariot: out.items.filter((i) => i.checked).map((i) => i.label),
      };
    },
  };
}

/** Ingrédients réels d'une fiche, sans les sous-titres « ## ». */
export function shoppingItems(recipe) {
  return (recipe.ingredients || []).filter((i) => !String(i).startsWith("## ")).map((label) => ({ label }));
}
