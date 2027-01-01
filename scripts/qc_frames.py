"""Blank-frame QC gate for DeltaProof renders.
Extracts three samples per scene from renders/master-16x9.mp4 using ffmpeg
and fails (exit 1) if any scene's center canvas looks blank/uniform.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageStat

FPS = 30.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Path to episodes/<slug>")
    parser.add_argument(
        "--min-stddev",
        type=float,
        default=12.0,
        help="Minimum RGB luminance stddev in center canvas",
    )
    args = parser.parse_args()

    ep_dir = Path(args.episode)
    video_path = ep_dir / "renders" / "master-16x9.mp4"
    props_path = ep_dir / "tmp" / "long-props.json"
    if not video_path.exists() or not props_path.exists():
        raise FileNotFoundError(f"Missing render or props: {video_path} / {props_path}")

    props = json.loads(props_path.read_text(encoding="utf-8"))
    intro_frames = int(props.get("introFrames", 60))
    scenes = props.get("scenes", [])
    qc_dir = ep_dir / "tmp" / "qc"
    qc_dir.mkdir(parents=True, exist_ok=True)

    # Account for the 1 prepended thumbnail frame (Frame 0)
    cursor = 1 + intro_frames
    failures = []
    for idx, scene in enumerate(scenes):
        dur = int(scene.get("durationInFrames", 180))
        for percent in (25, 50, 75):
            mid_frame = cursor + dur * percent // 100
            ts = mid_frame / FPS
            jpg = qc_dir / f"scene-{idx + 1:02d}-{scene['id']}-{percent}.jpg"

            cmd = [
                "ffmpeg",
                "-y",
                "-ss",
                f"{ts:.3f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                "-q:v",
                "3",
                str(jpg),
            ]
            subprocess.run(
                cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )

            img = Image.open(jpg).convert("RGB")
            w, h = img.size
            # Inspect center 70% of the canvas where visuals/charts live
            crop = img.crop(
                (int(w * 0.15), int(h * 0.15), int(w * 0.85), int(h * 0.85))
            )
            stat = ImageStat.Stat(crop)
            avg_std = sum(stat.stddev) / 3.0
            status = "PASS" if avg_std >= args.min_stddev else "FAIL"
            print(
                f"[FRAME QC {status}] Scene {idx + 1:02d} ({scene['id']}) @ {ts:.2f}s stddev={avg_std:.2f} -> {jpg.name}"
            )
            if status == "FAIL":
                failures.append((idx + 1, scene["id"], avg_std))
        cursor += dur

    if failures:
        print(
            f"\nQC GATE FAILED: {len(failures)} blank/uniform scene(s) detected: {failures}",
            file=sys.stderr,
        )
        sys.exit(1)
    print(
        f"\nQC GATE PASSED: All {len(scenes)} scenes have rich non-blank center visuals."
    )


if __name__ == "__main__":
    main()
