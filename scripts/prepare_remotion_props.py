"""Builds Remotion props JSONs (long + short) with narration-synced durations
and word-level timing.json captions, staging narration.wav into remotion/public/.
"""
import argparse
import json
import math
import shutil
from pathlib import Path


FPS = 30
INTRO_FRAMES = 60
OUTRO_FRAMES = 60


def word_count(text: str) -> int:
    return max(1, len(text.split()))


def allocate_frames(scenes: list[dict], total_sec: float, fps: int = FPS) -> list[dict]:
    total_frames = max(len(scenes) * fps * 3, int(math.ceil(total_sec * fps)))
    weights = [word_count(s["narration"]) for s in scenes]
    total_weight = sum(weights)
    out = []
    used = 0
    for idx, (scene, w) in enumerate(zip(scenes, weights)):
        if idx == len(scenes) - 1:
            dur = max(fps * 2, total_frames - used)
        else:
            dur = max(fps * 2, int(round(total_frames * (w / total_weight))))
            used += dur
        item = dict(scene)
        item["durationInFrames"] = dur
        out.append(item)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Path to episodes/<slug>")
    parser.add_argument("--remotion-dir", default="remotion", help="Path to remotion directory")
    args = parser.parse_args()

    ep_dir = Path(args.episode)
    remotion_dir = Path(args.remotion_dir)
    sb = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))

    timing_path = ep_dir / "audio" / "timing.json"
    wav_path = ep_dir / "audio" / "narration.wav"
    total_sec = len(sb["scenes"]) * 8.0
    words = []
    if timing_path.exists():
        timing = json.loads(timing_path.read_text(encoding="utf-8"))
        total_sec = float(timing.get("duration_sec", total_sec))
        words = timing.get("words", [])

    audio_file = ""
    if wav_path.exists():
        public_dir = remotion_dir / "public"
        public_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(wav_path, public_dir / "narration.wav")
        audio_file = "narration.wav"

    long_scenes = allocate_frames(sb["scenes"], total_sec)
    render_tmp = ep_dir / "tmp"
    render_tmp.mkdir(parents=True, exist_ok=True)

    long_props = {
        "title": sb["metadata"]["title"],
        "scenes": long_scenes,
        "audioFile": audio_file,
        "words": words,
        "introFrames": INTRO_FRAMES,
        "outroFrames": OUTRO_FRAMES,
    }
    (render_tmp / "long-props.json").write_text(json.dumps(long_props, indent=2), encoding="utf-8")

    # Build a crisp ~40s vertical Short cut referencing the selected scenes
    scene_map = {s["id"]: s for s in long_scenes}
    short_spec = sb["shorts"][0]
    raw_short_scenes = [scene_map[sid] for sid in short_spec["scene_ids"] if sid in scene_map]
    if not raw_short_scenes:
        raw_short_scenes = long_scenes[:2]
    target_short_sec = min(42.0, max(35.0, len(raw_short_scenes) * 14.0))
    short_scenes = allocate_frames(raw_short_scenes, target_short_sec)

    short_props = {
        "hookHeadline": short_spec["hook_headline"],
        "ctaLine": short_spec["cta_line"],
        "scenes": short_scenes,
        "audioFile": "",
        "words": [],
    }
    (render_tmp / "short-props.json").write_text(json.dumps(short_props, indent=2), encoding="utf-8")

    print(
        f"Prepared Remotion props for {sb['episode_slug']}: "
        f"{len(long_scenes)} scenes, {sum(s['durationInFrames'] for s in long_scenes) + INTRO_FRAMES + OUTRO_FRAMES} frames "
        f"({total_sec:.2f}s + 4s intro/outro), words={len(words)}, audio={'YES' if audio_file else 'NO'}, "
        f"short={target_short_sec:.1f}s"
    )


if __name__ == "__main__":
    main()
