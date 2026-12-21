# -*- coding: utf-8 -*-
"""Build WebP portraits for the roster, fighter sheets and practice tools.

The original 512px PNGs remain the source and social previews. Render each
size directly from the PNG so that thumbnails incur just one lossy encode.
Keep the original full-size URLs for sheets and high-density displays.

    python tools/build_avatars_webp.py          # (re)write any stale WebP
    python tools/build_avatars_webp.py --check  # gate: every PNG has a fresh WebP

The manifest fingerprints both the source and each output so a missing,
stale or damaged variant fails the gate independently of checkout times.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

TOOLS = Path(__file__).resolve().parent
AVATARS = TOOLS.parent / "docs" / "avatars"
MANIFEST = TOOLS / "source" / "avatar_webp.json"
QUALITY = 82
SIZES = (128, 320, 512)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_manifest() -> dict[str, dict[str, str]]:
    if MANIFEST.is_file():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {}


def variants(png: Path) -> dict[int, Path]:
    return {
        size: (AVATARS if size == 512 else AVATARS / str(size)) / (png.stem + ".webp")
        for size in SIZES
    }


def fingerprints(png: Path) -> dict[str, str]:
    return {"png": digest(png), **{
        str(size): digest(path) for size, path in variants(png).items() if path.is_file()
    }}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    manifest = load_manifest()
    pngs = sorted(AVATARS.glob("*.png"))
    current = {png.stem: fingerprints(png) for png in pngs}
    stale = [
        png for png in pngs
        if len(current[png.stem]) != 1 + len(SIZES) or manifest.get(png.stem) != current[png.stem]
    ]
    if args.check:
        expected = {path for png in pngs for path in variants(png).values()}
        orphans = sorted(set(AVATARS.rglob("*.webp")) - expected)
        problems = [f"stale or missing portrait variants: {png.stem}" for png in stale]
        problems += [f"unexpected WebP: {path.relative_to(AVATARS)}" for path in orphans]
        problems += [f"manifest lists a missing PNG: {slug}"
                     for slug in sorted(set(manifest) - set(current))]
        for line in problems:
            print(line)
        print(f"{len(pngs)} portraits, {len(expected)} WebP files, {len(problems)} problems")
        return 1 if problems else 0

    for png in stale:
        with Image.open(png) as image:
            for size, webp in variants(png).items():
                webp.parent.mkdir(exist_ok=True)
                scaled = image.resize((size, size), Image.Resampling.LANCZOS)
                scaled.save(webp, "WEBP", quality=QUALITY, method=6)
        current[png.stem] = fingerprints(png)
        print(f"wrote {len(SIZES)} sizes for {png.stem}")
    if current != manifest:
        MANIFEST.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(pngs)} portraits, {len(stale)} rebuilt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
