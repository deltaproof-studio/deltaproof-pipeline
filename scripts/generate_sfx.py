"""Synthesizes a 100% copyright-free procedural documentary ambient bed,
soft scene-transition whooshes, and subtle counter ticks using numpy + wave.
Outputs episodes/<slug>/audio/sfx_bed.wav (mixed at -30 dB during postprocess).
"""
import argparse
import json
import wave
from pathlib import Path

import numpy as np


SAMPLE_RATE = 44100
FPS = 30.0


def build_ambient_bed(duration_sec: float) -> np.ndarray:
    n = int(SAMPLE_RATE * duration_sec)
    t = np.linspace(0.0, duration_sec, n, endpoint=False, dtype=np.float32)

    # Dark minimalist D-minor harmonic drone (D2, A2, F3) with slow LFO breathing
    lfo1 = 0.65 + 0.35 * np.sin(2.0 * np.pi * 0.08 * t)
    lfo2 = 0.60 + 0.40 * np.sin(2.0 * np.pi * 0.05 * t + 1.1)
    drone = (
        0.48 * np.sin(2.0 * np.pi * 73.42 * t) * lfo1
        + 0.30 * np.sin(2.0 * np.pi * 110.00 * t) * lfo2
        + 0.14 * np.sin(2.0 * np.pi * 174.61 * t) * (0.5 + 0.5 * np.sin(2.0 * np.pi * 0.035 * t))
    )
    # Soft fade in/out
    fade_len = min(n // 4, int(SAMPLE_RATE * 2.0))
    if fade_len > 0:
        fade_in = np.linspace(0.0, 1.0, fade_len, dtype=np.float32)
        fade_out = np.linspace(1.0, 0.0, fade_len, dtype=np.float32)
        drone[:fade_len] *= fade_in
        drone[-fade_len:] *= fade_out
    return drone * 0.45


def add_whoosh(mix: np.ndarray, start_sec: float, rng: np.random.Generator):
    dur = 0.42
    n = int(SAMPLE_RATE * dur)
    idx0 = int(start_sec * SAMPLE_RATE)
    if idx0 < 0 or idx0 >= len(mix):
        return
    n = min(n, len(mix) - idx0)
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    # Simple moving-average lowpass for warm soft air sweep
    kernel = np.ones(45, dtype=np.float32) / 45.0
    smooth = np.convolve(noise, kernel, mode="same")
    env = np.sin(np.linspace(0.0, np.pi, n, dtype=np.float32)) ** 2
    mix[idx0 : idx0 + n] += smooth * env * 0.42


def add_tick(mix: np.ndarray, start_sec: float):
    dur = 0.03
    n = int(SAMPLE_RATE * dur)
    idx0 = int(start_sec * SAMPLE_RATE)
    if idx0 < 0 or idx0 >= len(mix):
        return
    n = min(n, len(mix) - idx0)
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    tone = np.sin(2.0 * np.pi * 1180.0 * t) * np.exp(-t * 120.0)
    mix[idx0 : idx0 + n] += tone * 0.12


def write_wav(path: Path, samples: np.ndarray):
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.98, 0.98)
    pcm16 = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm16.tobytes())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Path to episodes/<slug>")
    args = parser.parse_args()

    ep_dir = Path(args.episode)
    props_path = ep_dir / "tmp" / "long-props.json"
    if not props_path.exists():
        raise FileNotFoundError(f"Missing props file: {props_path}")
    props = json.loads(props_path.read_text(encoding="utf-8"))

    intro_frames = int(props.get("introFrames", 60))
    outro_frames = int(props.get("outroFrames", 60))
    scenes = props.get("scenes", [])
    total_frames = intro_frames + sum(int(s.get("durationInFrames", 180)) for s in scenes) + outro_frames
    total_sec = max(10.0, total_frames / FPS)

    mix = build_ambient_bed(total_sec)
    rng = np.random.default_rng(42)

    cursor = intro_frames
    for scene in scenes:
        t_start = cursor / FPS
        add_whoosh(mix, max(0.0, t_start - 0.15), rng)
        dur_sec = int(scene.get("durationInFrames", 180)) / FPS
        # Subtle soft ticks during animated chart progression
        for frac in (0.2, 0.4, 0.6, 0.8):
            add_tick(mix, t_start + dur_sec * frac)
        cursor += int(scene.get("durationInFrames", 180))
    add_whoosh(mix, max(0.0, cursor / FPS - 0.15), rng)

    # Normalize gently to ~ -12 dBFS peak; postprocess_ffmpeg applies -30 dB mix level
    peak = float(np.max(np.abs(mix))) or 1.0
    mix = mix / peak * 0.25

    out_path = ep_dir / "audio" / "sfx_bed.wav"
    write_wav(out_path, mix)
    print(f"Generated procedural SFX/ambient bed ({total_sec:.1f}s) -> {out_path}")


if __name__ == "__main__":
    main()
