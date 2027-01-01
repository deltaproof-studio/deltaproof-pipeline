"""Builds Remotion props JSONs (long + all Shorts) with narration-synced durations,
word-level timing.json captions, AND sliced per-Short narration audio + shifted
karaoke timestamps so every 9:16 Short has real voiceover and tight pacing.
"""
import argparse
import json
import math
import shutil
import subprocess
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


def compute_scene_time_windows(scenes: list[dict], total_sec: float) -> dict[str, tuple[float, float]]:
    weights = [word_count(s["narration"]) for s in scenes]
    total_weight = sum(weights)
    windows: dict[str, tuple[float, float]] = {}
    t = 0.0
    for idx, (scene, w) in enumerate(zip(scenes, weights)):
        dur = (total_sec - t) if idx == len(scenes) - 1 else total_sec * (w / total_weight)
        windows[scene["id"]] = (t, t + dur)
        t += dur
    return windows


def slice_audio_clip(src_wav: Path, dst_wav: Path, segments: list[tuple[float, float]]):
    """Concatenate one or more [start, end] spans from src_wav into dst_wav."""
    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    if len(segments) == 1:
        s0, s1 = segments[0]
        cmd = [
            "ffmpeg", "-y", "-ss", f"{s0:.3f}", "-to", f"{s1:.3f}",
            "-i", str(src_wav), "-c:a", "pcm_s16le", str(dst_wav),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return

    filter_parts = []
    concat_inputs = []
    for i, (s0, s1) in enumerate(segments):
        filter_parts.append(f"[0:a]atrim=start={s0:.3f}:end={s1:.3f},asetpts=PTS-STARTPTS[a{i}]")
        concat_inputs.append(f"[a{i}]")
    fc = ";".join(filter_parts) + f";{''.join(concat_inputs)}concat=n={len(segments)}:v=0:a=1[aout]"
    cmd = [
        "ffmpeg", "-y", "-i", str(src_wav),
        "-filter_complex", fc, "-map", "[aout]",
        "-c:a", "pcm_s16le", str(dst_wav),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def probe_duration(wav_path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav_path)],
        text=True,
    ).strip()
    return float(out)


def build_short_audio_and_words(
    short_id: str,
    short_scenes: list[dict],
    windows: dict[str, tuple[float, float]],
    words: list[dict],
    wav_path: Path,
    public_dir: Path,
    max_sec: float = 55.0,
) -> tuple[str, list[dict], list[dict], float]:
    """Slice real narration audio + shift word timestamps for one Short."""
    # Keep Shorts punchy (<=55s) by dropping trailing scenes if the full cut runs long
    chosen: list[dict] = []
    total = 0.0
    for sc in short_scenes:
        s0, s1 = windows[sc["id"]]
        d = max(1.0, s1 - s0)
        if chosen and total + d > max_sec:
            break
        chosen.append(sc)
        total += d

    if not wav_path.exists():
        target = min(42.0, max(35.0, total))
        return "", [], allocate_frames(chosen, target), target

    raw_spans = [windows[sc["id"]] for sc in chosen]
    # Merge adjacent spans so we don't insert needless cuts
    merged_spans: list[tuple[float, float]] = []
    for s0, s1 in raw_spans:
        if merged_spans and abs(s0 - merged_spans[-1][1]) < 0.05:
            merged_spans[-1] = (merged_spans[-1][0], s1)
        else:
            merged_spans.append((s0, s1))

    short_wav_name = f"{short_id}.wav"
    short_wav_path = public_dir / short_wav_name
    slice_audio_clip(wav_path, short_wav_path, merged_spans)
    actual_dur = probe_duration(short_wav_path)

    # Shift word timestamps into the sliced Short timeline
    shifted_words: list[dict] = []
    offset = 0.0
    for s0, s1 in merged_spans:
        for w in words:
            ws = float(w["start"])
            we = float(w["end"])
            if ws >= s0 - 0.05 and we <= s1 + 0.05:
                shifted_words.append({
                    "word": w["word"],
                    "start": round(max(0.0, ws - s0 + offset), 3),
                    "end": round(max(0.0, we - s0 + offset), 3),
                })
        offset += (s1 - s0)

    # Proportional frame durations summing to actual sliced Short audio
    timed_scenes = allocate_frames(chosen, actual_dur)
    return short_wav_name, shifted_words, timed_scenes, actual_dur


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

    public_dir = remotion_dir / "public"
    public_dir.mkdir(parents=True, exist_ok=True)
    audio_file = ""
    if wav_path.exists():
        shutil.copy2(wav_path, public_dir / "narration.wav")
        audio_file = "narration.wav"

    windows = compute_scene_time_windows(sb["scenes"], total_sec)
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

    # Build narrated Short props for EVERY short defined in storyboard.json (up to 3)
    scene_map = {s["id"]: s for s in sb["scenes"]}
    short_summaries = []
    for short_spec in sb.get("shorts", [])[:3]:
        sid = short_spec["id"]
        raw_short_scenes = [scene_map[scid] for scid in short_spec["scene_ids"] if scid in scene_map]
        if not raw_short_scenes:
            raw_short_scenes = sb["scenes"][:2]
        s_audio, s_words, s_scenes, s_dur = build_short_audio_and_words(
            short_id=sid,
            short_scenes=raw_short_scenes,
            windows=windows,
            words=words,
            wav_path=wav_path,
            public_dir=public_dir,
        )
        short_props = {
            "hookHeadline": short_spec["hook_headline"],
            "ctaLine": short_spec["cta_line"],
            "scenes": s_scenes,
            "audioFile": s_audio,
            "words": s_words,
        }
        (render_tmp / f"{sid}-props.json").write_text(json.dumps(short_props, indent=2), encoding="utf-8")
        short_summaries.append(f"{sid}={s_dur:.1f}s({'audio' if s_audio else 'silent'})")

    print(
        f"Prepared Remotion props for {sb['episode_slug']}: "
        f"{len(long_scenes)} scenes, {sum(s['durationInFrames'] for s in long_scenes) + INTRO_FRAMES + OUTRO_FRAMES} frames "
        f"({total_sec:.2f}s + 4s intro/outro), words={len(words)}, audio={'YES' if audio_file else 'NO'}, "
        f"shorts=[{', '.join(short_summaries)}]"
    )


if __name__ == "__main__":
    main()
