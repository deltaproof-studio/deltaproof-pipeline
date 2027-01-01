"""Fail before using a voice request or starting a long render."""

import json
import re
import sys
from pathlib import Path

import jsonschema


def check(board):
    jsonschema.validate(
        board, json.loads(Path("schemas/storyboard.schema.json").read_text())
    )
    scenes = board["scenes"]
    ids = {s["id"] for s in scenes}
    if len(ids) != len(scenes) or any(
        not re.fullmatch("[a-zA-Z0-9_-]+", i) for i in ids
    ):
        raise ValueError("Missing or duplicate scene IDs")
    meta = board["metadata"]
    if len(meta["sources"]) < 2 or not all(
        s["url"].startswith("https://") for s in meta["sources"]
    ):
        raise ValueError("Provide two traceable sources")
    shorts = board["shorts"]
    if not 2 <= len(shorts) <= 3:
        raise ValueError("Expected two or three original Shorts")
    titles = set()
    for spec in [meta, *shorts]:
        title, desc = spec["title"].strip(), spec["description"].strip()
        if (
            not title
            or not desc
            or len(title) > 100
            or len(desc.encode()) > 5000
            or title.lower() in titles
        ):
            raise ValueError("Empty, duplicate or oversized metadata")
        if re.search(
            r"YOUR_HANDLE|INSERT_|TODO|\[LINK\]|PLACEHOLDER|[<>]|\{\{",
            title + " " + desc,
            re.IGNORECASE,
        ):
            raise ValueError("Placeholder in copy")
        titles.add(title.lower())
    cuts = set()
    for n, short in enumerate(shorts, 1):
        cut = tuple(short["scene_ids"])
        if (
            short["id"] != f"short-{n:02d}"
            or not cut
            or not set(cut) <= ids
            or cut in cuts
        ):
            raise ValueError("Invalid or repeated short")
        cuts.add(cut)
    if board["episode_slug"] != "002-kelly-criterion-why-all-in-breaks":
        if not board.get("art_direction") or not board.get("thumbnail_text"):
            raise ValueError("Design episode-specific scenes and cover first")
        if any(len(s["narration"].split()) < 5 for s in scenes):
            raise ValueError("Missing usable scene narration")
        if sum(len(s["narration"]) for s in scenes) > 9500:
            raise ValueError("Tighten the script to fit one voice request")


def check_brand(slug: str):
    """Enforce single DeltaProof brand source of truth across the entire studio."""
    brand_dir = Path("brand")
    for req in ("deltaproof-brand-tokens.json", "deltaproof-logo-800x800.png", "deltaproof-logo.svg"):
        if not (brand_dir / req).exists():
            raise ValueError(f"Missing official brand asset: brand/{req}")
    renderer = Path("episodes") / slug / "film.cjs"
    if renderer.exists():
        src = renderer.read_text(encoding="utf-8")
        if "deltaproof-brand-tokens.json" not in src:
            raise ValueError(f"{renderer} must load brand/deltaproof-brand-tokens.json")
        if "deltaproof-logo" not in src and "profile_picture" not in src:
            raise ValueError(f"{renderer} must render the official DeltaProof logo asset")
        if re.search(r"['\"]Δ\s+DELTAPROOF['\"]", src):
            raise ValueError(f"{renderer} must not fake the logo with a plain text delta glyph")


if __name__ == "__main__":
    slug = sys.argv[1]
    check_brand(slug)
    board = json.loads(
        (Path("episodes") / slug / "storyboard.json").read_text(encoding="utf8")
    )
    if board["episode_slug"] != slug:
        raise ValueError("Mismatched slug")
    check(board)
    if slug != "002-kelly-criterion-why-all-in-breaks":
        from PIL import Image

        for name, size in (
            ("cover.png", (1280, 720)),
            ("cover-vertical.png", (1080, 1920)),
        ):
            with Image.open(Path("episodes") / slug / name) as im:
                if im.size != size:
                    raise ValueError("Check custom cover dimensions")
                im.verify()
    print("Story and package preflight passed")
