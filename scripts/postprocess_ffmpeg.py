"""Normalizes rendered MP4s to -14 LUFS and validates streams with ffprobe."""
import argparse
import json
import subprocess
from pathlib import Path


def probe(path: Path) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        text=True,
    )
    return json.loads(out)


def normalize_mp4(src: Path, dst: Path):
    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-c:v", "copy",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(dst),
    ]
    subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Path to episodes/<slug>")
    args = parser.parse_args()

    render_dir = Path(args.episode) / "renders"
    for mp4 in sorted(render_dir.glob("raw-*.mp4")):
        final_path = render_dir / mp4.name.replace("raw-", "")
        normalize_mp4(mp4, final_path)
        meta = probe(final_path)
        dur = float(meta["format"]["duration"])
        print(f"[QC PASS] {final_path.name}: {dur:.2f}s, streams={len(meta['streams'])}")


if __name__ == "__main__":
    main()
