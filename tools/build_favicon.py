# -*- coding: utf-8 -*-
"""Draw the site icon: docs/favicon.svg, favicon.ico and apple-touch-icon.png.

The mark is the site's own notation -- the 2x2 button grid every move on every
page is written in -- with button 1 and button 4 pressed. Two lit cells on a
diagonal is what keeps it from reading as a generic "apps" grid at 16px.

The SVG is written from the same numbers the raster sizes are drawn from, so
the three files cannot drift apart. The outputs are committed: PNG and ICO
bytes depend on the Pillow and zlib in use, and the build is meant to be
byte-reproducible without either (the gate checks that the files exist and are
linked, not that they can be redrawn).

    python tools/build_favicon.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

SITE = Path(__file__).resolve().parent.parent / "docs"

UNIT = 64  # the drawing's own coordinate space
BACKGROUND = "#0e1116"  # the hub's --bg
LIT = "#e9eef4"
ACCENT = "#6fb3ff"
GHOST_FILL = "#1b222b"  # the hub's --panel-alt
GHOST_LINE = "#3d4856"
CORNER = 14

# (x, y, size, radius, fill, outline) -- reading order, like `.tk-b`: 1 2 / 3 4
CELLS = (
    (9, 9, 20, 5, LIT, None),
    (36, 10, 18, 4, GHOST_FILL, GHOST_LINE),
    (10, 36, 18, 4, GHOST_FILL, GHOST_LINE),
    (35, 35, 20, 5, ACCENT, None),
)
STROKE = 2


def svg() -> str:
    rects = [
        f'<rect width="{UNIT}" height="{UNIT}" rx="{CORNER}" fill="{BACKGROUND}"/>'
    ]
    for x, y, size, radius, fill, outline in CELLS:
        stroke = (
            f' stroke="{outline}" stroke-width="{STROKE}"' if outline else ""
        )
        rects.append(
            f'<rect x="{x}" y="{y}" width="{size}" height="{size}" '
            f'rx="{radius}" fill="{fill}"{stroke}/>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {UNIT} {UNIT}">'
        + "".join(rects)
        + "</svg>\n"
    )


def raster(size: int, *, rounded: bool = True) -> Image.Image:
    """Draw at 8x and scale down: Pillow's own rounded corners are not smooth."""
    scale = 8 * max(1, size // UNIT + 1)
    side = UNIT * scale
    image = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    if rounded:
        draw.rounded_rectangle(
            (0, 0, side - 1, side - 1), radius=CORNER * scale, fill=BACKGROUND
        )
    else:
        # iOS cuts its own corners and paints transparency black
        draw.rectangle((0, 0, side, side), fill=BACKGROUND)
    for x, y, cell, radius, fill, outline in CELLS:
        half = STROKE / 2 if outline else 0
        box = (
            (x - half) * scale,
            (y - half) * scale,
            (x + cell + half) * scale - 1,
            (y + cell + half) * scale - 1,
        )
        draw.rounded_rectangle(
            box,
            radius=(radius + half) * scale,
            fill=fill,
            outline=outline,
            width=STROKE * scale if outline else 0,
        )
    return image.resize((size, size), Image.LANCZOS)


def main() -> int:
    (SITE / "favicon.svg").write_text(svg(), encoding="utf-8", newline="\n")
    # each size drawn on its own rather than scaled from the 48px one
    raster(48).save(
        SITE / "favicon.ico",
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48)],
        append_images=[raster(16), raster(32)],
    )
    raster(180, rounded=False).convert("RGB").save(
        SITE / "apple-touch-icon.png", format="PNG", optimize=True
    )
    for name in ("favicon.svg", "favicon.ico", "apple-touch-icon.png"):
        print(f"wrote docs/{name} ({(SITE / name).stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
