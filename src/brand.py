"""Edustain brand mark: the "priority ladder".

A capital E drawn as a sorted bar chart: a y-axis (the spine) and three bars ranked longest to shortest.
The top bar, the highest priority, carries the signal coral. One geometry feeds every asset (SVG + PNG),
so the logo, favicon and in-app header can never drift apart.

Run:  python src/brand.py   -> writes dashboard/static/*.svg|png and docs/brand/*
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "dashboard" / "static"
BRAND_DIR = ROOT / "docs" / "brand"

INK = "#12302A"
BLUE = "#EE5D36"
BLUE_ON_DARK = "#FF8A66"
PAPER = "#FDFEFC"

# Geometry on a 48 x 48 grid: (x, y, w, h, radius, role)
MARK = [
    (9, 8, 5, 32, 1.5, "axis"),
    (16, 8, 25, 8, 2, "top"),
    (16, 20, 19.5, 8, 2, "bar"),
    (16, 32, 15, 8, 2, "bar"),
]


def _rects(colors: dict[str, str], dx: float = 0, dy: float = 0, scale: float = 1) -> str:
    out = []
    for x, y, w, h, r, role in MARK:
        out.append(f'<rect x="{dx + x * scale:g}" y="{dy + y * scale:g}" width="{w * scale:g}" '
                   f'height="{h * scale:g}" rx="{r * scale:g}" fill="{colors[role]}"/>')
    return "".join(out)


def mark_svg(variant: str = "color") -> str:
    colors = {
        "color": {"axis": INK, "top": BLUE, "bar": INK},
        "mono": {"axis": INK, "top": INK, "bar": INK},
        "inverse": {"axis": PAPER, "top": BLUE_ON_DARK, "bar": PAPER},
    }[variant]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" role="img" aria-label="Edustain">'
            f'{_rects(colors)}</svg>')


def tile_svg() -> str:
    """App icon / favicon: inverse mark on an ink tile."""
    colors = {"axis": PAPER, "top": BLUE_ON_DARK, "bar": PAPER}
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" role="img" aria-label="Edustain">'
            f'<rect width="48" height="48" rx="10" fill="{INK}"/>{_rects(colors, dx=2.4, dy=2.4, scale=0.9)}</svg>')


def lockup_svg(variant: str = "color") -> str:
    """Horizontal lockup: mark + wordmark. Wordmark uses Schibsted Grotesk with system fallbacks."""
    colors = {"color": {"axis": INK, "top": BLUE, "bar": INK},
              "inverse": {"axis": PAPER, "top": BLUE_ON_DARK, "bar": PAPER}}[variant]
    text = INK if variant == "color" else PAPER
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 212 48" role="img" aria-label="Edustain">'
            f'{_rects(colors)}'
            f'<text x="54" y="35" font-family="\'Schibsted Grotesk\', \'Public Sans\', \'Segoe UI\', sans-serif" '
            f'font-size="29" font-weight="700" letter-spacing="-0.6" fill="{text}">Edustain</text></svg>')


def png(size: int, path: Path, tile: bool = True) -> None:
    from PIL import Image, ImageDraw

    ss = 4  # supersample for smooth corners
    s = size * ss
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = s / 48
    if tile:
        d.rounded_rectangle([0, 0, s - 1, s - 1], radius=10 * k, fill=INK)
        colors, dx, sc = {"axis": PAPER, "top": BLUE_ON_DARK, "bar": PAPER}, 2.4, 0.9
    else:
        colors, dx, sc = {"axis": INK, "top": BLUE, "bar": INK}, 0, 1
    for x, y, w, h, r, role in MARK:
        x0, y0 = (dx + x * sc) * k, (dx + y * sc) * k
        d.rounded_rectangle([x0, y0, x0 + w * sc * k, y0 + h * sc * k], radius=r * sc * k, fill=colors[role])
    img.resize((size, size), Image.LANCZOS).save(path)


def main() -> None:
    STATIC.mkdir(parents=True, exist_ok=True)
    BRAND_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "logo.svg": lockup_svg("color"), "logo-inverse.svg": lockup_svg("inverse"),
        "mark.svg": mark_svg("color"), "mark-mono.svg": mark_svg("mono"),
        "mark-inverse.svg": mark_svg("inverse"), "icon.svg": tile_svg(),
    }
    for name, svg in files.items():
        for folder in (STATIC, BRAND_DIR):
            (folder / name).write_text(svg, encoding="utf-8")
    for size in (16, 32, 64, 180, 512):
        png(size, BRAND_DIR / f"icon-{size}.png")
    png(64, STATIC / "icon-64.png")
    png(512, STATIC / "icon-512.png")
    print("brand assets written")


if __name__ == "__main__":
    main()
