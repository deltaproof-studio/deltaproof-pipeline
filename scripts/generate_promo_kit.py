"""Generates a ready-to-post 15-second promo clip (promo-15s.mp4) and tailored
social_posts.md (LinkedIn, Reddit, Show HN) pointing back to the GitHub repo
and @DeltaProof for every shipped episode. Zero extra TTS calls.
"""
import argparse
import json
import subprocess
from pathlib import Path


REPO_URL = "https://github.com/deltaproof-studio/deltaproof-pipeline"
CHANNEL_URL = "https://www.youtube.com/@DeltaProof"


def cut_promo_clip(src_mp4: Path, dst_mp4: Path, duration_sec: float = 15.0):
    dst_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-ss", "0", "-t", f"{duration_sec:.1f}",
        "-i", str(src_mp4),
        "-c:v", "libx264", "-preset", "fast", "-crf", "22",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        str(dst_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def build_social_posts(sb: dict) -> str:
    slug = sb["episode_slug"]
    title = sb["metadata"]["title"]
    first_para = sb["metadata"]["description"].splitlines()[0].strip()
    hook = sb["shorts"][0]["hook_headline"] if sb.get("shorts") else title
    tags = " ".join(f"#{t.replace(' ', '')}" for t in sb["metadata"].get("tags", [])[:5])

    return f"""# Social Promo Kit — {slug}

Attach `promo-15s.mp4` as a **native video** when posting on LinkedIn or Reddit.

---

## LinkedIn Draft
```text
New episode rendered 100% from code for $0/mo: {title}

{first_para}

Built end-to-end with the open-source DeltaProof pipeline:
→ Deterministic code visuals (simulations, SVG/Canvas/Manim)
→ Gemini 3.8 TTS (v1beta, SHA-256 cached) + Whisper Audio QC
→ Free public GitHub Actions rendering + Blank-Frame QC Gate
→ Procedural copyright-free audio normalized to -14 LUFS

Open-source pipeline (star if helpful): {REPO_URL}
YouTube (@DeltaProof): {CHANNEL_URL}

{tags} #OpenSource #GitHubActions #Python #DataVisualization
```

---

## Reddit Draft (`r/opensource`, `r/SideProject`, `r/dataisbeautiful`, `r/Python`)
**Title:** `{hook} — rendered 100% from code ($0/mo open-source pipeline)`

**Comment:**
```text
Full source (MIT licensed): {REPO_URL}
Watch on @DeltaProof: {CHANNEL_URL}

Every episode is simulated & animated in code, narration-verified with faster-whisper + FFmpeg Audio QC, checked by a Blank-Frame QC Gate, and rendered on free public GitHub Actions runners.
```

---

## Hacker News / IndieHackers Snippet
```text
New simulation episode on DeltaProof ({title}) built with the open-source $0/mo pipeline: {REPO_URL}
```
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Path to episodes/<slug>")
    parser.add_argument("--duration", type=float, default=15.0)
    args = parser.parse_args()

    ep_dir = Path(args.episode)
    sb = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
    renders = ep_dir / "renders"
    renders.mkdir(parents=True, exist_ok=True)

    src = renders / "short-01.mp4"
    if not src.exists():
        src = renders / "master-16x9.mp4"

    promo_mp4 = renders / "promo-15s.mp4"
    if src.exists():
        cut_promo_clip(src, promo_mp4, duration_sec=args.duration)
        print(f"Generated 15s promo clip -> {promo_mp4}")

    social_md = renders / "social_posts.md"
    social_md.write_text(build_social_posts(sb), encoding="utf-8")
    print(f"Generated social promo kit -> {social_md}")


if __name__ == "__main__":
    main()
