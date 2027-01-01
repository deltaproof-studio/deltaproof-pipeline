"""Extracts word-level timestamps from narration.wav using faster-whisper (CPU-friendly).

Decodes audio via ffmpeg to 16 kHz mono float32 PCM before passing to
faster-whisper so alignment never breaks on PyAV API changes, and cleans
stray spaces before punctuation/percent signs (e.g. "60 %" -> "60%", "7 .5" -> "7.5").
"""
import argparse
import json
import os
import re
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


def clean_text(text: str) -> str:
    text = re.sub(r"\s+([%,.;:!?])", r"\1", text)
    text = re.sub(r"(\d)\s*\.\s*(\d)", r"\1.\2", text)
    text = re.sub(r"\$\s+(\d)", r"$\1", text)
    return text.strip()


def merge_punctuation_words(raw_words: list[dict]) -> list[dict]:
    merged: list[dict] = []
    for w in raw_words:
        tok = w["word"].strip()
        if not tok:
            continue
        if merged and re.match(r"^([%,.;:!?]+|\.\d+)$", tok):
            merged[-1]["word"] = merged[-1]["word"] + tok
            merged[-1]["end"] = w["end"]
        elif merged and tok in ("%", "×") and merged[-1]["word"][-1:].isdigit():
            merged[-1]["word"] = merged[-1]["word"] + tok
            merged[-1]["end"] = w["end"]
        else:
            merged.append({"word": tok, "start": w["start"], "end": w["end"]})
    return merged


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

    raw_words = []
    srt_lines = []
    idx = 1
    for seg in segments:
        srt_lines.append(f"{idx}\n{format_srt_ts(seg.start)} --> {format_srt_ts(seg.end)}\n{clean_text(seg.text)}\n")
        idx += 1
        for w in (seg.words or []):
            raw_words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})

    words = merge_punctuation_words(raw_words)
    timing = {"duration_sec": round(info.duration, 3), "word_count": len(words), "words": words}
    timing_json = json.dumps(timing, indent=2)
    (ep_dir / "audio" / "timing.json").write_text(timing_json, encoding="utf-8")
    (ep_dir / "audio" / "captions.json").write_text(timing_json, encoding="utf-8")
    (ep_dir / "audio" / "captions.srt").write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"Aligned {len(words)} cleaned words ({timing['duration_sec']}s) -> timing.json, captions.json & captions.srt")


if __name__ == "__main__":
    main()
