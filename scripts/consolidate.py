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


STATUS_RANK = {"complete": 0, "a_verifier": 1, "incomplete": 2}


def worst_status(statuses):
    statuses = [s for s in statuses if s in STATUS_RANK] or ["a_verifier"]
    return max(statuses, key=STATUS_RANK.get)


# (page, titre ou None) -> note de renvoi vers une variante/doublon
CROSS_REFS = {
    (109, None): "Voir aussi la version quasi complète en page 115 (Cheese cake Nutella).",
    (115, None): "Voir aussi la variante (liste d'ingrédients) en page 109.",
    (83, None): "Voir aussi la version dédiée noix de coco en page 106.",
    (106, None): "Voir aussi la version aux amandes (variante noix de coco) en page 83.",
    (2, "Flan aux œufs"): "Voir aussi autre version du Flan aux œufs en page 90 (Flan aux œufs).",
    (90, "Flan aux œufs"): "Voir aussi autre version du Flan aux œufs en page 2 (Flan aux œufs).",
    (6, "Nems"): "Voir aussi autre version des Nems (brouillon p. 6, copie au propre p. 11) en page 11 (Nems).",
    (11, "Nems"): "Voir aussi autre version des Nems (brouillon p. 6, copie au propre p. 11) en page 6 (Nems).",
    (10, "Croquants fondants"): "Voir aussi même recette de Croquants fondants recopiée en page 18 (Croquants fondants).",
    (18, "Croquants fondants"): "Voir aussi même recette de Croquants fondants recopiée en page 10 (Croquants fondants).",
    (14, "Polenta douce"): "Voir aussi autre version de la polenta douce en page 108 (Poulenta Douce mamy Gaby).",
    (108, "Poulenta Douce mamy Gaby"): "Voir aussi autre version de la polenta douce en page 14 (Polenta douce).",
    (20, "Meringue"): "Voir aussi autre recette de meringue en page 97 (Meringue).",
    (97, "Meringue"): "Voir aussi autre recette de meringue en page 20 (Meringue).",
    (49, "Gâteau des rois MAP"): "Voir aussi autre version du gâteau des rois en page 63 (Gâteau des Rois).",
    (63, "Gâteau des Rois"): "Voir aussi autre version du gâteau des rois en page 49 (Gâteau des rois MAP).",
    (57, "Cookies"): "Voir aussi autre recette de cookies en page 102 (Cookies NY).",
    (102, "Cookies NY"): "Voir aussi autre recette de cookies en page 57 (Cookies).",
    (68, "Navettes provençales"): "Voir aussi autre recette de navettes en page 111 (Navettes).",
    (111, "Navettes"): "Voir aussi autre recette de navettes en page 68 (Navettes provençales).",
    (5, "Croquants"): "Voir aussi recette proche de croquants en page 95 (Croquant aux amandes (Gisèle)).",
    (95, "Croquant aux amandes (Gisèle)"): "Voir aussi recette proche de croquants en page 5 (Croquants). Voir aussi recette proche de croquants aux amandes en page 9 (Croquettes aux amandes).",
    (9, "Croquettes aux amandes"): "Voir aussi recette proche de croquants aux amandes en page 95 (Croquant aux amandes (Gisèle)).",
}


def main():
    with open(os.path.join(DATA_DIR, "pages.json"), encoding="utf-8") as f:
        pages_meta = {p["page"]: p for p in json.load(f)}

    raw_pages = {}
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "batch_*.json"))):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        for p in d["pages"]:
            raw_pages[p["page"]] = p

    assert len(raw_pages) == len(pages_meta), (
        f"{len(pages_meta)} pages attendues, {len(raw_pages)} transcrites : "
        f"manquantes {sorted(set(pages_meta) - set(raw_pages))}")

    # Flatten (page, idx, recipe)
    entries = {}
    ordered_keys = []
    for page_num in sorted(raw_pages):
        p = raw_pages[page_num]
        for idx, r in enumerate(p["recipes"]):
            key = (page_num, idx)
            entries[key] = r
            ordered_keys.append(key)

    # Multi-page merges, deduced from "continuation_of_previous": the continuation
    # is attached to the last recipe of the closest previous page with recipes.
    merges = {}
    owner = {}
    prev_last = None
    for page_num in sorted(raw_pages):
        recs = raw_pages[page_num]["recipes"]
        for idx, r in enumerate(recs):
            key = (page_num, idx)
            if r.get("continuation_of_previous") and prev_last is not None:
                anchor = owner.get(prev_last, prev_last)
                merges.setdefault(anchor, []).append(key)
                owner[key] = anchor
        if recs:
            prev_last = (page_num, len(recs) - 1)
    absorbed = {k for conts in merges.values() for k in conts}

    def filter_split_issues(issues, anchor_page):
        """Remove issues that were only caused by a recipe being split across pages."""
        drop_patterns = []
        if anchor_page == 84:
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
        elif anchor_page == 104:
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

            if g_idx > 0 and page_num == 98:
                if r.get("ingredients"):
                    ingredients.append("## Pour le bouillon")
                if r.get("steps"):
                    steps.append("Préparation du bouillon :")
            elif g_idx == 1 and page_num == 84:
                if r.get("steps"):
                    steps.append("Préparation des coques de macarons :")
            elif g_idx == 2 and page_num == 84:
                if r.get("steps"):
                    steps.append("Préparation de la ganache ivoire :")

            ingredients.extend(r.get("ingredients") or [])
            steps.extend(r.get("steps") or [])
            notes.extend(r.get("notes") or [])
            tags.extend(r.get("tags") or [])
            issues.extend(r.get("issues") or [])

        issues = filter_split_issues(issues, page_num)
        if len(group) > 1:
            # Points qui ne decrivent que la coupure de page (la suite est fusionnee)
            other_pages = {f"page {k[0]}" for k in group_keys}
            split_words = ("continu", "suite", "début de la recette", "ingrédients laissés vides")
            issues = [i for i in issues
                      if not (any(pg in i.lower() for pg in other_pages)
                              and any(w in i.lower() for w in split_words))]
        issues = dedup_list(issues)
        notes = dedup_list(notes)
        tags = dedup_list([t.lower() for t in tags])

        # Determine merged status
        if page_num == 84:
            status = "a_verifier" if issues else "complete"
        elif page_num == 98:
            status = "complete" if not issues else "a_verifier"
        elif page_num == 104:
            status = "a_verifier" if issues else "complete"
        else:
            parts = []
            for r in group:
                st = r.get("status")
                # Une partie "incomplete" uniquement parce qu'elle est coupee : la suite est fusionnee
                if len(group) > 1 and st == "incomplete" and not any(
                        w in i.lower() for i in issues for w in ("incomplet", "manque", "s'arrête", "aucune étape")):
                    st = "a_verifier"
                parts.append(st)
            status = worst_status(parts)
            if status == "a_verifier" and not issues:
                status = "complete"

        title = base["title"].strip()
        base_slug = slugify(title)
        used_slugs[base_slug] += 1
        slug = base_slug if used_slugs[base_slug] == 1 else f"{base_slug}-{used_slugs[base_slug]}"

        # Cross-reference note for duplicate/variant recipes
        for (ref_page, ref_title), note in CROSS_REFS.items():
            if ref_page == page_num and (ref_title is None or ref_title == title):
                notes.append(note)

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
            "recipeIngredient": [i for i in r["ingredients"] if not i.startswith("## ")],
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
        "# Carnet de recettes de Myriam : points à vérifier",
        "",
        f"Analyse réalisée sur **{len(raw_pages)} pages manuscrites** : **{len(recipes)} recettes** identifiées :",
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
        lines.append(f"### {r['title']} ({pages_lbl}, *{r['category']}*)")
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
        lines.append(f"### {r['title']} ({pages_lbl}, *{r['category']}*)")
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
        lines.append(f"- **{r['title']}** ({pages_lbl}, *{r['category']}*)")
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
