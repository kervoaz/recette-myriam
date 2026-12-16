"""Generate crisp PWA icons (SVG + PNG 180/192/512) for Carnet de Recettes de Myriam."""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS_DIR = os.path.join(ROOT, "docs", "icons")

SVG_ICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="112" fill="#B8533A"/>
  <rect x="116" y="86" width="284" height="340" rx="28" fill="#FAF6F0"/>
  <rect x="116" y="86" width="38" height="340" rx="14" fill="#8C3924"/>
  <path d="M188 164h164M188 214h164M188 264h120" stroke="#2A211B" stroke-width="18" stroke-linecap="round"/>
  <path d="M294 334c0-20 16-36 36-36s36 16 36 36c0 15-9 28-22 33v23h-28v-23c-13-5-22-18-22-33z" fill="#B8533A"/>
</svg>
"""


def draw_png_icon(size: int) -> Image.Image:
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Warm terracotta rounded square background
    r_bg = int(s * 0.22)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=r_bg, fill=(184, 83, 58, 255))

    # Cream notebook page
    x0, y0, x1, y1 = int(s * 0.225), int(s * 0.168), int(s * 0.785), int(s * 0.832)
    d.rounded_rectangle([x0, y0, x1, y1], radius=int(s * 0.055), fill=(250, 246, 240, 255))

    # Darker spine binding
    spine_w = int(s * 0.075)
    d.rounded_rectangle([x0, y0, x0 + spine_w, y1], radius=int(s * 0.028), fill=(140, 57, 36, 255))

    # Bookmark ribbon at top right
    bx0, bx1 = int(s * 0.64), int(s * 0.71)
    by0, by1 = y0, int(s * 0.30)
    d.polygon(
        [(bx0, by0), (bx1, by0), (bx1, by1), ((bx0 + bx1) // 2, by1 - int(s * 0.03)), (bx0, by1)],
        fill=(184, 83, 58, 255),
    )

    # Handwritten-style recipe lines
    ink = (42, 33, 27, 255)
    muted = (110, 96, 85, 255)
    lw = max(2, int(s * 0.032))
    lx0 = int(s * 0.365)
    for idx, (y_frac, w_frac, col) in enumerate([
        (0.36, 0.30, ink),
        (0.47, 0.33, muted),
        (0.57, 0.28, muted),
        (0.67, 0.20, muted),
    ]):
        ly = int(s * y_frac)
        lx1 = lx0 + int(s * w_frac)
        h = lw if idx == 0 else int(lw * 0.78)
        d.rounded_rectangle([lx0, ly - h // 2, lx1, ly + h // 2], radius=h // 2, fill=col)

    return img.resize((size, size), Image.Resampling.LANCZOS)


def main():
    os.makedirs(ICONS_DIR, exist_ok=True)
    with open(os.path.join(ICONS_DIR, "icon.svg"), "w", encoding="utf-8") as f:
        f.write(SVG_ICON)

    for size, name in [(180, "apple-touch-icon.png"), (192, "icon-192.png"), (512, "icon-512.png")]:
        im = draw_png_icon(size)
        im.save(os.path.join(ICONS_DIR, name), format="PNG", optimize=True)
    print(f"Generated icons in {ICONS_DIR}")


if __name__ == "__main__":
    main()
