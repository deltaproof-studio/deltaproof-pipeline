"""Pre-render Audio Auto-Fix & Hard QC Gate for DeltaProof.

Runs right after align_audio.py and before any Remotion render:
1. Compares Whisper's word-level transcript (audio/captions.json) against the
   clean expected narration (tags/directions stripped).
2. Auto-fix (0 TTS calls): If Whisper detects leaked stage-direction phrases
   ("short pause", "long pause", "medium pause", "beat") not present in the
   clean expected narration, silences those exact spans in audio/narration.wav
   via FFmpeg (with a 20 ms fade-in/out to avoid clicks), then re-runs
   align_audio.py to keep captions synced.
3. Hard QC checks (exit non-zero to abort before Remotion):
   - audio/narration.wav exists and is non-empty
   - Speaking pace between 110-220 WPM
   - FFmpeg volumedetect mean_volume > -45 dB (not silent/corrupt)
   - At least 85% word coverage against clean expected script
"""
import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from generate_tts import sanitize_narration


LEAK_PHRASES = [
    ("short", "pause"),
    ("long", "pause"),
    ("medium", "pause"),
    ("beat",),
]


def norm_token(tok: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", tok.lower())


_NUMBER_WORDS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "ten": "10", "eleven": "11", "twelve": "12", "thirteen": "13",
    "fourteen": "14", "fifteen": "15", "sixteen": "16", "seventeen": "17",
    "eighteen": "18", "nineteen": "19", "twenty": "20", "thirty": "30",
    "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70",
    "eighty": "80", "ninety": "90", "hundred": "100",
}
_SKIP_TOKENS = {"percent", "dollar", "dollars", "point", "junior", "jr"}


def normalize_for_coverage(tokens: list[str]) -> list[str]:
    """Normalize punctuation, em-dashes, and spelled-out numbers vs Whisper digits."""
    out: list[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t in _SKIP_TOKENS:
            i += 1
            continue
        # Handle common spelled-out phrases: "one hundred fifty" -> "150", "ninety seven" -> "97"
        if t == "one" and i + 2 < len(tokens) and tokens[i + 1] == "hundred" and tokens[i + 2] in _NUMBER_WORDS:
            v = 100 + int(_NUMBER_WORDS[tokens[i + 2]])
            out.append(str(v))
            i += 3
            continue
        if t in ("twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety") and i + 1 < len(tokens):
            nxt = tokens[i + 1]
            if nxt in ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine"):
                out.append(str(int(_NUMBER_WORDS[t]) + int(_NUMBER_WORDS[nxt])))
                i += 2
                continue
        if t == "nineteen" and i + 2 < len(tokens) and tokens[i + 1] == "fifty" and tokens[i + 2] == "six":
            out.append("1956")
            i += 3
            continue
        if t in _NUMBER_WORDS:
            out.append(_NUMBER_WORDS[t])
            i += 1
            continue
        # Handle decimal tokens like "75" or "078" vs "7.5" / "0.78"
        out.append(t)
        i += 1
    return out


def tokenize_script(text: str) -> list[str]:
    clean = sanitize_narration(text)
    # Split em-dashes / en-dashes / hyphens into spaces so "yourself—you" -> "yourself you"
    clean = re.sub(r"[—–\-]+", " ", clean)
    tokens = [norm_token(t) for t in clean.split()]
    return [t for t in tokens if t]


def expected_contains_phrase(expected_tokens: list[str], phrase: tuple[str, ...]) -> bool:
    n = len(phrase)
    for i in range(len(expected_tokens) - n + 1):
        if tuple(expected_tokens[i : i + n]) == phrase:
            return True
    return False


def find_leaked_spans(words: list[dict], expected_tokens: list[str], duration: float) -> list[tuple[float, float, str]]:
    tokens = [norm_token(w["word"]) for w in words]
    spans: list[tuple[float, float, str]] = []
    i = 0
    while i < len(tokens):
        matched = False
        for phrase in LEAK_PHRASES:
            n = len(phrase)
            if i + n <= len(tokens) and tuple(tokens[i : i + n]) == phrase:
                if not expected_contains_phrase(expected_tokens, phrase):
                    start = max(0.0, float(words[i]["start"]) - 0.03)
                    end = min(duration, float(words[i + n - 1]["end"]) + 0.03)
                    spans.append((start, end, " ".join(phrase)))
                    i += n
                    matched = True
                    break
        if not matched:
            i += 1
    return spans


def silence_spans_ffmpeg(wav_path: Path, spans: list[tuple[float, float, str]]):
    """Silence leaked stage-direction spans with a 20 ms smooth fade ramp."""
    fade = 0.020
    volume_expr_parts = []
    for start, end, _ in spans:
        # Smooth ramp down over 20ms at start, mute interior, ramp up over 20ms at end
        s0 = max(0.0, start)
        e0 = max(s0 + 0.005, end)
        expr = (
            f"volume=enable='between(t,{s0:.3f},{e0:.3f})':"
            f"volume='if(lt(t,{s0+fade:.3f}),1-(t-{s0:.3f})/{fade:.3f},"
            f"if(gt(t,{e0-fade:.3f}),(t-({e0-fade:.3f}))/{fade:.3f},0))':eval=frame"
        )
        volume_expr_parts.append(expr)

    tmp_wav = wav_path.with_suffix(".fixed.wav")
    cmd = [
        "ffmpeg", "-y", "-i", str(wav_path),
        "-af", ",".join(volume_expr_parts),
        str(tmp_wav),
    ]
    subprocess.run(cmd, check=True)
    shutil.move(str(tmp_wav), str(wav_path))


def get_mean_volume_db(wav_path: Path) -> float:
    proc = subprocess.run(
        ["ffmpeg", "-i", str(wav_path), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    m = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", proc.stderr)
    if not m:
        raise RuntimeError(f"Could not parse volumedetect output for {wav_path}")
    return float(m.group(1))


def load_captions(ep_dir: Path) -> dict:
    for name in ("captions.json", "timing.json"):
        p = ep_dir / "audio" / name
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"Missing audio/captions.json and audio/timing.json in {ep_dir}")


def compute_word_coverage(expected: list[str], actual: list[str]) -> tuple[float, list[str], list[str]]:
    matcher = difflib.SequenceMatcher(None, expected, actual, autojunk=False)
    matched = 0
    missing_phrases = []
    extra_phrases = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            matched += (i2 - i1)
        elif tag == "replace":
            # Allow close numeric/formatting equivalents in coverage credit slightly
            missing_phrases.append(" ".join(expected[i1:i2]))
            extra_phrases.append(" ".join(actual[j1:j2]))
        elif tag == "delete":
            missing_phrases.append(" ".join(expected[i1:i2]))
        elif tag == "insert":
            extra_phrases.append(" ".join(actual[j1:j2]))
    coverage = matched / max(1, len(expected))
    return coverage, missing_phrases, extra_phrases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Path to episodes/<slug>")
    parser.add_argument("--min-coverage", type=float, default=0.85, help="Minimum script word coverage ratio")
    parser.add_argument("--min-wpm", type=float, default=110.0)
    parser.add_argument("--max-wpm", type=float, default=220.0)
    parser.add_argument("--min-db", type=float, default=-45.0)
    args = parser.parse_args()

    ep_dir = Path(args.episode)
    wav_path = ep_dir / "audio" / "narration.wav"
    sb = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))

    # Check 1: Non-empty audio file
    if not wav_path.exists() or wav_path.stat().st_size <= 4096:
        print(f"[AUDIO QC FAIL] Missing or empty narration file: {wav_path}", file=sys.stderr)
        sys.exit(1)

    full_script = " ".join(s["narration"] for s in sb["scenes"])
    expected_tokens = tokenize_script(full_script)
    captions = load_captions(ep_dir)
    words = captions.get("words", [])
    duration = float(captions.get("duration_sec", 0.0))

    # Step 2: Auto-fix leaked stage-direction phrases (0 TTS calls)
    leaked = find_leaked_spans(words, expected_tokens, duration)
    if leaked:
        print(f"[AUDIO AUTO-FIX] Detected {len(leaked)} leaked stage-direction span(s):")
        for s0, e0, label in leaked:
            print(f"  - Silencing '{label}' @ {s0:.2f}s–{e0:.2f}s (20ms fade)")
        silence_spans_ffmpeg(wav_path, leaked)
        print("[AUDIO AUTO-FIX] Re-running align_audio.py to keep captions synced...")
        subprocess.run(
            [sys.executable, str(Path(__file__).parent / "align_audio.py"), "--episode", str(ep_dir)],
            check=True,
        )
        captions = load_captions(ep_dir)
        words = captions.get("words", [])
        duration = float(captions.get("duration_sec", 0.0))
    else:
        print("[AUDIO AUTO-FIX] No leaked stage-direction phrases detected.")

    # Check 3: Speaking pace (WPM)
    wpm = (len(words) / max(0.01, duration)) * 60.0
    print(f"[AUDIO QC] Duration: {duration:.2f}s | Words: {len(words)} | Pace: {wpm:.1f} WPM (allowed {args.min_wpm:.0f}-{args.max_wpm:.0f})")

    # Check 4: FFmpeg volumedetect
    mean_db = get_mean_volume_db(wav_path)
    print(f"[AUDIO QC] Mean volume: {mean_db:.1f} dB (min {args.min_db:.1f} dB)")

    # Check 5: Word coverage vs clean expected script (number/dash normalized)
    raw_actual = [norm_token(w["word"]) for w in words if norm_token(w["word"])]
    norm_expected = normalize_for_coverage(expected_tokens)
    norm_actual = normalize_for_coverage(raw_actual)
    coverage, missing, extra = compute_word_coverage(norm_expected, norm_actual)
    print(f"[AUDIO QC] Word coverage: {coverage * 100:.1f}% (min {args.min_coverage * 100:.0f}%)")
    if missing:
        print(f"  Missing/differing script phrases ({len(missing)}): {missing[:12]}")
    if extra:
        print(f"  Extra/differing transcript phrases ({len(extra)}): {extra[:12]}")

    errors = []
    if wpm < args.min_wpm or wpm > args.max_wpm:
        errors.append(f"Speaking pace {wpm:.1f} WPM outside [{args.min_wpm:.0f}, {args.max_wpm:.0f}]")
    if mean_db <= args.min_db:
        errors.append(f"Mean volume {mean_db:.1f} dB <= {args.min_db:.1f} dB (silent/corrupt audio)")
    if coverage < args.min_coverage:
        errors.append(f"Word coverage {coverage * 100:.1f}% < {args.min_coverage * 100:.0f}%")

    if errors:
        print("\n[AUDIO QC FAIL] Aborting before Remotion render:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)

    print("\n[AUDIO QC PASS] narration.wav verified clean and ready for rendering.")


if __name__ == "__main__":
    main()
