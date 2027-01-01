"""Builds Remotion props JSONs (long + short) with narration-synced durations
from storyboard.json and audio/timing.json, and stages narration.wav into
remotion/public/ for clean cloud and local rendering.
"""
import argparse
import json
import math
import shutil
from pathlib import Path


FPS = 30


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
    if timing_path.exists():
        timing = json.loads(timing_path.read_text(encoding="utf-8"))
        total_sec = float(timing.get("duration_sec", total_sec))

    audio_file = ""
    if wav_path.exists():
        public_dir = remotion_dir / "public"
        public_dir.mkdir(parents=True, exist_ok=True)
        dst = public_dir / "narration.wav"
        shutil.copy2(wav_path, dst)
        audio_file = "narration.wav"

    long_scenes = allocate_frames(sb["scenes"], total_sec)
    render_tmp = ep_dir / "tmp"
    render_tmp.mkdir(parents=True, exist_ok=True)

    long_props = {
        "title": sb["metadata"]["title"],
        "scenes": long_scenes,
        "audioFile": audio_file,
    }
    (render_tmp / "long-props.json").write_text(json.dumps(long_props, indent=2), encoding="utf-8")

    scene_map = {s["id"]: s for s in long_scenes}
    short_spec = sb["shorts"][0]
    short_scenes = [scene_map[sid] for sid in short_spec["scene_ids"] if sid in scene_map]
    if not short_scenes:
        short_scenes = long_scenes[:2]
    # Note: Shorts use visual beats without the full misaligned long-form track
    # unless a dedicated trimmed short audio file exists.
    short_props = {
        "hookHeadline": short_spec["hook_headline"],
        "ctaLine": short_spec["cta_line"],
        "scenes": short_scenes,
        "audioFile": "",
    }
    (render_tmp / "short-props.json").write_text(json.dumps(short_props, indent=2), encoding="utf-8")

    print(
        f"Prepared Remotion props for {sb['episode_slug']}: "
        f"{len(long_scenes)} scenes, {sum(s['durationInFrames'] for s in long_scenes)} frames "
        f"({total_sec:.2f}s), audio={'YES' if audio_file else 'NO'}"
    )


if __name__ == "__main__":
    main()
