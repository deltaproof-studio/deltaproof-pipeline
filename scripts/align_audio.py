"""Extracts word-level timestamps from narration.wav using faster-whisper (CPU-friendly).

Decodes audio via ffmpeg to 16 kHz mono float32 PCM before passing to
faster-whisper so alignment never breaks on PyAV API changes.
"""
import argparse
import json
import os
import subprocess
from pathlib import Path

import numpy as np
from dotenv import load_dotenv


def format_srt_ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def load_audio_ffmpeg(wav_path: Path, sample_rate: int = 16000) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(wav_path),
        "-f", "f32le", "-ac", "1", "-ar", str(sample_rate), "-",
    ]
    pcm = subprocess.check_output(cmd)
    return np.frombuffer(pcm, dtype=np.float32)


def main():
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Path to episodes/<slug>")
    args = parser.parse_args()

    ep_dir = Path(args.episode)
    wav_path = ep_dir / "audio" / "narration.wav"
    if not wav_path.exists():
        raise FileNotFoundError(f"Missing audio file: {wav_path}")

    from faster_whisper import WhisperModel

    model_name = os.getenv("WHISPER_MODEL", "small.en")
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    audio = load_audio_ffmpeg(wav_path, sample_rate=16000)
    segments, info = model.transcribe(audio, word_timestamps=True)

    words = []
    srt_lines = []
    idx = 1
    for seg in segments:
        srt_lines.append(f"{idx}\n{format_srt_ts(seg.start)} --> {format_srt_ts(seg.end)}\n{seg.text.strip()}\n")
        idx += 1
        for w in (seg.words or []):
            words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})

    timing = {"duration_sec": round(info.duration, 3), "word_count": len(words), "words": words}
    (ep_dir / "audio" / "timing.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")
    (ep_dir / "audio" / "captions.srt").write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"Aligned {len(words)} words ({timing['duration_sec']}s) -> timing.json & captions.srt")


if __name__ == "__main__":
    main()
