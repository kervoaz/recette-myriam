"""Regenerate data/mealie-export.json and a-verifier.md from data/recipes.json."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")


def format_recipe_origin(r: dict) -> str:
    pages = r.get("source_pages") or []
    notebook_pages = [p for p in pages if p.get("kind") != "imported"]
    if notebook_pages:
        return ", ".join(f"p.{p['page']:03d}" for p in notebook_pages)
    stype = r.get("source_type") or ""
    if stype == "gemini":
        return "exportée depuis Gemini"
    if stype == "video":
        return "importée depuis une vidéo"
    if stype in ("web", "pdf"):
        return "importée depuis un lien web"
    if stype in ("photo", "image") or pages:
        return "ajoutée depuis une photo"
    return "ajoutée via assistant"


def build_mealie_export(recipes: list) -> list:
    mealie = []
    for r in recipes:
        entry = {
            "@context": "https://schema.org",
            "@type": "Recipe",
            "identifier": r["id"],
            "name": r["title"],
            "recipeCategory": r["category"],
            "keywords": ", ".join(r.get("tags") or []),
            "recipeYield": r.get("servings") or "",
            "prepTime": r.get("prep_time") or "",
            "cookTime": r.get("cook_time") or "",
            "recipeIngredient": [
                i
                for i in (r.get("ingredients") or [])
                if not i.startswith("## ") and not i.startswith("—")
            ],
            "recipeInstructions": [
                {"@type": "HowToStep", "text": s} for s in (r.get("steps") or [])
            ],
            "description": " | ".join(
                (r.get("notes") or [])
                + (
                    [f"Température : {r['temperature']}"]
                    if r.get("temperature")
                    else []
                )
                + ([f"Appareil : {r['appliance']}"] if r.get("appliance") else [])
            ),
            "image": [p["image"] for p in (r.get("source_pages") or [])],
        }
        if r.get("source_url"):
            entry["isBasedOn"] = r["source_url"]
            entry["orgURL"] = r["source_url"]
        mealie.append(entry)
    return mealie


def build_a_verifier_md(recipes: list) -> str:
    incompletes = [r for r in recipes if r.get("status") == "incomplete"]
    a_verifier = [r for r in recipes if r.get("status") == "a_verifier"]
    completes = [r for r in recipes if r.get("status") == "complete"]

    lines = [
        "# Recettes à vérifier ou compléter avec Myriam",
        "",
        f"Sur **{len(recipes)} recettes** extraites :",
        f"- 🟢 **{len(completes)} complètes** (prêtes à l'emploi)",
        f"- 🟠 **{len(a_verifier)} à vérifier** (petit doute de lecture, quantité imprécise ou titre déduit)",
        f"- 🔴 **{len(incompletes)} incomplètes** (étapes manquantes, fin coupée ou simple liste d'ingrédients)",
        "",
        "---",
        "",
        "## 🔴 Recettes incomplètes (prioritaires)",
        "",
    ]
    for r in incompletes:
        pages_str = format_recipe_origin(r)
        lines.append(f"### [ ] {r['title']} ({pages_str}) — *{r['category']}*")
        for iss in r.get("issues") or []:
            lines.append(f"- {iss}")
        if not r.get("steps"):
            lines.append("- **Action** : dicter ou rédiger les étapes de préparation.")
        lines.append("")

    lines += [
        "---",
        "",
        "## 🟠 Recettes à vérifier (doutes ponctuels)",
        "",
    ]
    for r in a_verifier:
        pages_str = format_recipe_origin(r)
        lines.append(f"### [ ] {r['title']} ({pages_str}) — *{r['category']}*")
        if r.get("title_inferred"):
            lines.append(
                "- *Titre absent sur le carnet (titre proposé automatiquement à valider).*"
            )
        for iss in r.get("issues") or []:
            lines.append(f"- {iss}")
        lines.append("")

    return "\n".join(lines)


def main():
    recipes_path = os.path.join(DATA_DIR, "recipes.json")
    with open(recipes_path, encoding="utf-8") as f:
        recipes = json.load(f)

    mealie = build_mealie_export(recipes)
    with open(
        os.path.join(DATA_DIR, "mealie-export.json"), "w", encoding="utf-8"
    ) as f:
        json.dump(mealie, f, ensure_ascii=False, indent=2)

    md = build_a_verifier_md(recipes)
    with open(os.path.join(ROOT, "a-verifier.md"), "w", encoding="utf-8") as f:
        f.write(md)

    print(
        f"Synced mealie-export.json and a-verifier.md ({len(recipes)} recipes)"
    )


if __name__ == "__main__":
    main()
