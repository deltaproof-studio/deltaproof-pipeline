"""Generates high-CTR DeltaProof thumbnails:
- 1280x720 thumbnail.png (YouTube thumbnails.set + Frame 0 of master-16x9.mp4)
- 1080x1920 thumbnail-short.png (Frame 0 of short-01.mp4)
"""
import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


BRAND_DIR = Path(__file__).resolve().parent.parent / "brand"
BRAND_TOKENS = json.loads((BRAND_DIR / "deltaproof-brand-tokens.json").read_text(encoding="utf-8"))
LOGO_PATH = BRAND_DIR / BRAND_TOKENS.get("youtube_assets", {}).get("profile_picture", "deltaproof-logo-800x800.png")


def _hex(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


BG = _hex(BRAND_TOKENS["colors"]["bg_obsidian"])
GRID = _hex(BRAND_TOKENS["colors"]["grid_line"])
COBALT = _hex(BRAND_TOKENS["colors"]["primary_cobalt"])
SKY = _hex(BRAND_TOKENS["colors"]["primary_sky"])
EMERALD = _hex(BRAND_TOKENS["colors"]["accent_mint"])
RED = (239, 68, 68)
RED_SOFT = (248, 113, 113)
WHITE = _hex(BRAND_TOKENS["colors"]["text_primary"])
SLATE = _hex(BRAND_TOKENS["colors"]["text_muted"])


def load_font(size: int, bold: bool = True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def derive_hook(sb: dict) -> str:
    slug = sb.get("episode_slug", "")
    if "kelly" in slug:
        return "60 WINS?"
    metric = sb.get("scenes", [{}])[0].get("on_screen_metric", "")
    if metric and len(metric) <= 14:
        return metric.upper()
    return "THE MATH TRAP"


def draw_grid(draw: ImageDraw.ImageDraw, w: int, h: int, step: int = 64):
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=GRID, width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=GRID, width=1)


def draw_curves(draw: ImageDraw.ImageDraw, x0: int, y0: int, cw: int, ch: int):
    # Climbing emerald curve (Kelly 20%) vs crashing red curve (Overbet 50%)
    base_y = y0 + int(ch * 0.68)
    draw.line([(x0, base_y), (x0 + cw, base_y)], fill=(100, 116, 139), width=3)

    emerald_pts = []
    red_pts = []
    n = 60
    for i in range(n + 1):
        u = i / n
        x = x0 + int(u * cw)
        ye = base_y - int((u ** 1.35) * ch * 0.62)
        yr = base_y + int((1 - math.exp(-3.4 * u)) * ch * 0.28)
        emerald_pts.append((x, ye))
        red_pts.append((x, yr))

    draw.line(emerald_pts, fill=EMERALD, width=12, joint="curve")
    draw.line(red_pts, fill=RED, width=12, joint="curve")

    ex, ey = emerald_pts[-1]
    rx, ry = red_pts[-1]
    draw.ellipse([ex - 16, ey - 16, ex + 16, ey + 16], fill=WHITE, outline=EMERALD, width=6)
    draw.ellipse([rx - 16, ry - 16, rx + 16, ry + 16], fill=WHITE, outline=RED, width=6)

    label_font = load_font(34, bold=True)
    draw.text((ex - 140, ey - 62), "$749", fill=EMERALD, font=label_font)
    draw.text((rx - 135, ry - 62), "$3.34", fill=RED_SOFT, font=label_font)


def draw_badge(img: Image.Image, draw: ImageDraw.ImageDraw, x: int, y: int, text: str):
    font = load_font(28, bold=True)
    draw.rounded_rectangle([x, y, x + 286, y + 62], radius=31, fill=_hex(BRAND_TOKENS["colors"]["bg_surface"]), outline=COBALT, width=3)
    if LOGO_PATH.exists():
        logo = Image.open(LOGO_PATH).convert("RGBA").resize((46, 46), Image.Resampling.LANCZOS)
        mask = Image.new("L", (46, 46), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 46, 46), fill=255)
        img.paste(logo, (x + 10, y + 8), mask)
    draw.text((x + 68, y + 15), "Delta", fill=WHITE, font=font)
    dw = draw.textbbox((0, 0), "Delta", font=font)[2]
    draw.text((x + 68 + dw, y + 15), "Proof", fill=SKY, font=font)


def make_landscape(sb: dict, out_path: Path):
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), BG)
    draw = ImageDraw.Draw(img)
    draw_grid(draw, w, h, step=64)

    # Subtle contrast panel on right for chart
    draw.rounded_rectangle([590, 90, 1220, 630], radius=28, fill=(12, 20, 36), outline=(38, 52, 74), width=3)
    draw_curves(draw, 630, 130, 550, 460)

    draw_badge(img, draw, 64, 72, BRAND_TOKENS["brand"].upper())

    hook = derive_hook(sb)
    hook_font = load_font(122, bold=True)
    lines = hook.split(" ", 1) if len(hook) >= 8 and " " in hook else [hook]
    yy = 195
    for idx, ln in enumerate(lines):
        color = RED_SOFT if idx == 0 else WHITE
        draw.text((64, yy), ln, fill=color, font=hook_font)
        yy += 130

    sub_font = load_font(36, bold=True)
    draw.text((68, yy + 28), "$100 TO $3.34", fill=SKY, font=sub_font)
    meta_font = load_font(24, bold=False)
    draw.text((68, yy + 84), "100 FLIPS    /    50% AT RISK", fill=SLATE, font=meta_font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")


def make_vertical(sb: dict, out_path: Path):
    w, h = 1080, 1920
    img = Image.new("RGB", (w, h), BG)
    draw = ImageDraw.Draw(img)
    draw_grid(draw, w, h, step=60)

    draw_badge(img, draw, 395, 160, BRAND_TOKENS["brand"].upper())

    hook = derive_hook(sb)
    hook_font = load_font(154, bold=True)
    lines = hook.split(" ", 1) if len(hook) >= 8 and " " in hook else [hook]
    yy = 310
    for idx, ln in enumerate(lines):
        color = RED_SOFT if idx == 0 else WHITE
        bbox = draw.textbbox((0, 0), ln, font=hook_font)
        tw = bbox[2] - bbox[0]
        draw.text(((w - tw) // 2, yy), ln, fill=color, font=hook_font)
        yy += 168

    sub_font = load_font(48, bold=True)
    sub = "60% WINNING COIN FLIP"
    sbbox = draw.textbbox((0, 0), sub, font=sub_font)
    draw.text(((w - (sbbox[2] - sbbox[0])) // 2, yy + 40), sub, fill=SKY, font=sub_font)

    draw.rounded_rectangle([80, 880, 1000, 1620], radius=34, fill=(12, 20, 36), outline=(38, 52, 74), width=4)
    draw_curves(draw, 130, 940, 820, 620)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Path to episodes/<slug>")
    args = parser.parse_args()

    ep_dir = Path(args.episode)
    sb = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
    renders = ep_dir / "renders"
    renders.mkdir(parents=True, exist_ok=True)

    thumb_main = renders / "thumbnail.png"
    thumb_short = renders / "thumbnail-short.png"
    if sb["episode_slug"] != "002-kelly-criterion-why-all-in-breaks":
        # Do not reuse the launch artwork or its numbers on unrelated stories.
        for name, target, size in (("cover.png",thumb_main,(1280,720)),("cover-vertical.png",thumb_short,(1080,1920))):
            with Image.open(ep_dir/name) as img:
                if img.size != size:
                    raise ValueError("Wrong custom cover size")
                img.convert("RGB").save(target)
        return
    make_landscape(sb, thumb_main)
    make_vertical(sb, thumb_short)
    print(f"Generated thumbnails -> {thumb_main} (1280x720) & {thumb_short} (1080x1920)")


if __name__ == "__main__":
    main()
