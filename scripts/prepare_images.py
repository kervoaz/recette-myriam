"""Renumerote toutes les photos par ordre chronologique (= ordre du classeur)
et prepare les versions web (EXIF redresse, 1600 px max, JPEG q82).

- Les pages deja traitees gardent leur image redressee existante (renommee).
- Les nouvelles photos sont redressees via EXIF ; une rotation supplementaire
  peut etre forcee via EXTRA_ROTATION_CCW (fichier -> degres anti-horaires).
- Met a jour data/pages.json et le champ "page"/"image" des data/batch_*.json.
"""
import glob, json, os, sys, shutil
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\zou\dev\ZOU\recette-myriam\Photos-1-001"
IMG_DIR = os.path.join(ROOT, "docs", "images")
DATA = os.path.join(ROOT, "data")

# Corrections manuelles apres verification visuelle (fichier -> degres CCW)
EXTRA_ROTATION_CCW = {}
if os.path.exists(os.path.join(DATA, "rotations.json")):
    EXTRA_ROTATION_CCW = json.load(open(os.path.join(DATA, "rotations.json"), encoding="utf-8"))

def main():
    pages_path = os.path.join(DATA, "pages.json")
    old_pages = json.load(open(pages_path, encoding="utf-8"))
    by_file_old = {p["original_file"]: p for p in old_pages}

    files = sorted(f for f in os.listdir(SRC) if f.lower().endswith(".jpg"))
    new_num = {f: i + 1 for i, f in enumerate(files)}
    old_to_new = {p["page"]: new_num[p["original_file"]] for p in old_pages}
    if all(o == n for o, n in old_to_new.items()) and len(files) == len(old_pages):
        print("Rien a faire."); return

    # 1. Renommer les images existantes via un dossier temporaire
    tmp = os.path.join(IMG_DIR, "_tmp")
    os.makedirs(tmp, exist_ok=True)
    for p in old_pages:
        shutil.move(os.path.join(ROOT, "docs", p["image"]), os.path.join(tmp, f"{p['original_file']}"))

    pages = []
    for f in files:
        n = new_num[f]
        dst = os.path.join(IMG_DIR, f"page-{n:03d}.jpg")
        exif_ori = Image.open(os.path.join(SRC, f)).getexif().get(274)
        if f in by_file_old:
            shutil.move(os.path.join(tmp, f), dst)
            im = Image.open(dst)
            is_new = False
        else:
            im = ImageOps.exif_transpose(Image.open(os.path.join(SRC, f)))
            rot = EXTRA_ROTATION_CCW.get(f, 0)
            if rot:
                im = im.rotate(rot, expand=True)
            im.thumbnail((1600, 1600))
            im.convert("RGB").save(dst, quality=82, optimize=True)
            is_new = True
        pages.append({"page": n, "original_file": f, "image": f"images/page-{n:03d}.jpg",
                      "width": im.width, "height": im.height, "exif_orientation": exif_ori,
                      "processed": not is_new})
    os.rmdir(tmp)
    json.dump(pages, open(pages_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # 2. Renumeroter les lots deja transcrits
    for path in sorted(glob.glob(os.path.join(DATA, "batch_*.json"))):
        d = json.load(open(path, encoding="utf-8"))
        for p in d["pages"]:
            if p["page"] in old_to_new:
                p["page"] = old_to_new[p["page"]]
                p["image"] = f"images/page-{p['page']:03d}.jpg"
        json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({str(k): v for k, v in old_to_new.items()},
              open(os.path.join(DATA, "page_renumbering.json"), "w"), indent=1)
    print(f"{len(files)} pages, {sum(not p['processed'] for p in pages)} nouvelles.")
    print("ancien -> nouveau :", old_to_new)

if __name__ == "__main__":
    main()
