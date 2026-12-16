import glob
import json
import os
import re
import unicodedata
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")


def slugify(text: str) -> str:
    text = text.strip().strip("[]")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return text or "recette"


def dedup_list(items):
    seen = set()
    out = []
    for item in items or []:
        if not item:
            continue
        key = item.strip().lower()
        if key not in seen:
            seen.add(key)
            out.append(item.strip())
    return out


def first_non_empty(*vals):
    for v in vals:
        if v is not None and str(v).strip() and str(v).strip().lower() != "null":
            return str(v).strip()
    return None


def main():
    with open(os.path.join(DATA_DIR, "pages.json"), encoding="utf-8") as f:
        pages_meta = {p["page"]: p for p in json.load(f)}

    raw_pages = {}
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "batch_*.json"))):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        for p in d["pages"]:
            raw_pages[p["page"]] = p

    assert len(raw_pages) == 39, f"Expected 39 pages, got {len(raw_pages)}"

    # Flatten (page, idx, recipe)
    entries = {}
    ordered_keys = []
    for page_num in range(1, 40):
        p = raw_pages[page_num]
        for idx, r in enumerate(p["recipes"]):
            key = (page_num, idx)
            entries[key] = r
            ordered_keys.append(key)

    # Multi-page merges: anchor_key -> list of continuation keys
    merges = {
        (8, 0): [(9, 0), (10, 0)],
        (22, 0): [(23, 0)],
        (28, 0): [(29, 0)],
    }
    absorbed = {k for conts in merges.values() for k in conts}

    def filter_split_issues(issues, anchor_page):
        """Remove issues that were only caused by a recipe being split across pages."""
        drop_patterns = []
        if anchor_page == 8:
            drop_patterns = [
                "aucune étape",
                "sans titre",
                "sans liste",
                "sans quantités",
                "page précédente",
                "page 8",
                "page suivante",
                "recette continue",
            ]
        elif anchor_page == 28:
            drop_patterns = [
                "page suivante",
                "page précédente",
                "verso",
                "recto",
                "aucune étape",
                "sans liste d'ingrédients",
            ]
        if not drop_patterns:
            return issues
        kept = []
        for iss in issues:
            low = iss.lower()
            if any(pat in low for pat in drop_patterns):
                continue
            kept.append(iss)
        return kept

    recipes = []
    used_slugs = Counter()

    for key in ordered_keys:
        if key in absorbed:
            continue
        page_num, idx = key
        group_keys = [key] + merges.get(key, [])
        group = [entries[k] for k in group_keys]
        base = group[0]

        # Build merged ingredients & steps
        ingredients = []
        steps = []
        notes = []
        tags = []
        issues = []
        source_pages = []
        seen_pages = set()

        for g_idx, (gk, r) in enumerate(zip(group_keys, group)):
            pnum = gk[0]
            if pnum not in seen_pages:
                seen_pages.add(pnum)
                meta = pages_meta[pnum]
                source_pages.append({
                    "page": pnum,
                    "image": meta["image"],
                    "original_file": meta["original_file"],
                })

            if g_idx > 0 and page_num == 22:
                if r.get("ingredients"):
                    ingredients.append("— Pour le bouillon —")
                if r.get("steps"):
                    steps.append("Préparation du bouillon :")
            elif g_idx == 1 and page_num == 8:
                if r.get("steps"):
                    steps.append("Préparation des coques de macarons :")
            elif g_idx == 2 and page_num == 8:
                if r.get("steps"):
                    steps.append("Préparation de la ganache ivoire :")

            ingredients.extend(r.get("ingredients") or [])
            steps.extend(r.get("steps") or [])
            notes.extend(r.get("notes") or [])
            tags.extend(r.get("tags") or [])
            issues.extend(r.get("issues") or [])

        issues = dedup_list(filter_split_issues(issues, page_num))
        notes = dedup_list(notes)
        tags = dedup_list([t.lower() for t in tags])

        # Determine merged status
        if page_num == 8:
            status = "a_verifier" if issues else "complete"
        elif page_num == 22:
            status = "complete" if not issues else "a_verifier"
        elif page_num == 28:
            status = "a_verifier" if issues else "complete"
        else:
            status = base.get("status", "a_verifier")

        title = base["title"].strip()
        base_slug = slugify(title)
        used_slugs[base_slug] += 1
        slug = base_slug if used_slugs[base_slug] == 1 else f"{base_slug}-{used_slugs[base_slug]}"

        # Cross-reference note for duplicate/variant recipes
        if page_num == 33:
            notes.append("Voir aussi la version quasi complète en page 39 (Cheese cake Nutella).")
        elif page_num == 39:
            notes.append("Voir aussi la variante (liste d'ingrédients) en page 33.")
        elif page_num == 7:
            notes.append("Voir aussi la version dédiée noix de coco en page 30.")
        elif page_num == 30:
            notes.append("Voir aussi la version aux amandes (variante noix de coco) en page 7.")

        recipe_obj = {
            "id": f"r-{len(recipes) + 1:02d}",
            "slug": slug,
            "title": title,
            "title_inferred": bool(base.get("title_inferred", False)),
            "category": base.get("category", "Autre"),
            "tags": tags,
            "appliance": first_non_empty(*(r.get("appliance") for r in group)),
            "servings": first_non_empty(*(r.get("servings") for r in group)),
            "prep_time": first_non_empty(*(r.get("prep_time") for r in group)),
            "cook_time": first_non_empty(*(r.get("cook_time") for r in group)),
            "rest_time": first_non_empty(*(r.get("rest_time") for r in group)),
            "temperature": first_non_empty(*(r.get("temperature") for r in group)),
            "ingredients": ingredients,
            "steps": steps,
            "notes": dedup_list(notes),
            "status": status,
            "issues": issues,
            "source_pages": source_pages,
        }
        recipes.append(recipe_obj)

    # Save canonical recipes.json
    recipes_path = os.path.join(DATA_DIR, "recipes.json")
    with open(recipes_path, "w", encoding="utf-8") as f:
        json.dump(recipes, f, ensure_ascii=False, indent=2)

    # Save Mealie-compatible schema.org/Recipe JSON-LD export
    mealie_export = []
    for r in recipes:
        desc_parts = []
        if r["notes"]:
            desc_parts.append("Notes : " + " ".join(r["notes"]))
        if r["issues"]:
            desc_parts.append("À vérifier : " + " | ".join(r["issues"]))
        pages_str = ", ".join(f"p.{p['page']:02d} ({p['original_file']})" for p in r["source_pages"])
        desc_parts.append(f"Source carnet manuscrit : {pages_str}")

        mealie_export.append({
            "@context": "https://schema.org",
            "@type": "Recipe",
            "name": r["title"],
            "description": "\n".join(desc_parts),
            "recipeCategory": [r["category"]],
            "keywords": ", ".join(r["tags"]),
            "recipeYield": r["servings"] or "",
            "recipeIngredient": [i for i in r["ingredients"] if not i.startswith("—")],
            "recipeInstructions": [
                {"@type": "HowToStep", "text": s} for s in r["steps"]
            ],
            "tool": [r["appliance"]] if r["appliance"] else [],
        })

    mealie_path = os.path.join(DATA_DIR, "mealie-export.json")
    with open(mealie_path, "w", encoding="utf-8") as f:
        json.dump(mealie_export, f, ensure_ascii=False, indent=2)

    # Generate a-verifier.md report
    incomplete = [r for r in recipes if r["status"] == "incomplete"]
    to_check = [r for r in recipes if r["status"] == "a_verifier"]
    complete = [r for r in recipes if r["status"] == "complete"]

    lines = [
        "# Carnet de recettes de Myriam — Points à vérifier",
        "",
        f"Analyse réalisée sur **39 pages manuscrites** → **{len(recipes)} recettes** identifiées :",
        f"- 🔴 **{len(incomplete)} recettes incomplètes** (étapes, ingrédients ou suite manquants)",
        f"- 🟠 **{len(to_check)} recettes à vérifier** (doute de lecture, rature, titre ou détail manquant)",
        f"- 🟢 **{len(complete)} recettes complètes** (prêtes à cuisiner)",
        "",
        "---",
        "",
        "## 🔴 Recettes incomplètes (à compléter)",
        "",
    ]

    for r in incomplete:
        pages_lbl = ", ".join(f"p.{p['page']:02d}" for p in r["source_pages"])
        lines.append(f"### {r['title']} ({pages_lbl} — *{r['category']}*)")
        for iss in r["issues"]:
            lines.append(f"- [ ] {iss}")
        lines.append("")

    lines.extend([
        "---",
        "",
        "## 🟠 Recettes à vérifier (doutes de lecture ou petits détails)",
        "",
    ])

    for r in to_check:
        pages_lbl = ", ".join(f"p.{p['page']:02d}" for p in r["source_pages"])
        lines.append(f"### {r['title']} ({pages_lbl} — *{r['category']}*)")
        for iss in r["issues"]:
            lines.append(f"- [ ] {iss}")
        lines.append("")

    lines.extend([
        "---",
        "",
        "## 🟢 Recettes complètes",
        "",
    ])
    for r in complete:
        pages_lbl = ", ".join(f"p.{p['page']:02d}" for p in r["source_pages"])
        lines.append(f"- **{r['title']}** ({pages_lbl} — *{r['category']}*)")
    lines.append("")

    report_path = os.path.join(ROOT, "a-verifier.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    # Print summary stats
    print(f"Total recipes: {len(recipes)}")
    print(f"  complete:   {len(complete)}")
    print(f"  a_verifier: {len(to_check)}")
    print(f"  incomplete: {len(incomplete)}")
    print("Categories:")
    for cat, cnt in Counter(r["category"] for r in recipes).most_common():
        print(f"  {cat}: {cnt}")


if __name__ == "__main__":
    main()
