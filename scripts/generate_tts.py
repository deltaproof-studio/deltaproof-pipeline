"""Modular Gemini 3.8 TTS generator (batched to minimize RPD usage).

Uses Gemini 3.8 Flash TTS (`gemini-3.8-flash-tts`) on the v1beta API.
Narration tone/pacing is passed via structured `speech_metadata` on each Part
rather than inline text directions.

Includes:
- Pre-TTS sanitizer that strips/normalizes plain-text and bracketed stage
  directions so they are never spoken aloud.
- Content-based caching and a hard daily reservation before any new request.
"""

import argparse
import json
import os
import re
import wave
from pathlib import Path

import budget
from dotenv import load_dotenv

DEFAULT_MODEL = "gemini-3.8-flash-tts"
FALLBACK_MODELS = (
    DEFAULT_MODEL,
    "gemini-3.8-flash-lite-tts",
    "gemini-3.1-flash-tts",
    "gemini-2.5-flash-tts",
)
DEFAULT_API_VERSION = "v1beta"
DEFAULT_VOICE = "Charon"
DEFAULT_STYLE = (
    "Calm, crisp, authoritative neutral US English documentary narrator. "
    "Measured pace, clear articulation of numbers and formulas, engaging without hype."
)

# Patterns for bracketed, parenthesized, angle-bracketed, or bare stage directions
_STAGE_DIR_PATTERNS = [
    r"<\s*(?:short|medium|long)?\s*pause\s*>",
    r"<\s*beat\s*>",
    r"\[\s*(?:short|medium|long)?\s*pause\s*\]",
    r"\(\s*(?:short|medium|long)?\s*pause\s*\)",
    r"\[\s*beat\s*\]",
    r"\(\s*beat\s*\)",
    r"(?<!\w)(?:short|medium|long)\s+pause[.,;:!?]*(?!\w)",
]


def sanitize_narration(text: str) -> str:
    """Remove plain-text and bracketed stage directions so TTS never speaks them."""
    cleaned = text
    for pat in _STAGE_DIR_PATTERNS:
        cleaned = re.sub(pat, " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+([.,;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def write_audio(
    path: Path, audio_bytes: bytes, mime_type: str = "", sample_rate: int = 24000
):
    """Write Gemini TTS audio bytes to disk.

    Gemini 3.8 TTS returns standard RIFF WAV (`audio/wav`) on unary requests by
    default. Only wrap with a WAV header if legacy raw PCM is returned.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    is_wav = mime_type.lower().startswith("audio/wav") or audio_bytes[:4] == b"RIFF"
    if is_wav:
        path.write_bytes(audio_bytes)
        return
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_bytes)


def main():
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--storyboard", required=True, help="Path to episode storyboard.json"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate narration.wav even if it already exists",
    )
    args = parser.parse_args()

    sb_path = Path(args.storyboard)
    episode_dir = sb_path.parent
    sb = json.loads(sb_path.read_text(encoding="utf-8"))

    out_wav = episode_dir / "audio" / "narration.wav"
    out_wav.parent.mkdir(parents=True, exist_ok=True)

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in environment or .env")

    from google import genai
    from google.genai import errors, types

    api_version = os.getenv("GEMINI_API_VERSION", DEFAULT_API_VERSION)
    model = os.getenv("GEMINI_TTS_MODEL", DEFAULT_MODEL)
    voice = os.getenv("GEMINI_TTS_VOICE", DEFAULT_VOICE)
    default_style = os.getenv("GEMINI_TTS_STYLE", DEFAULT_STYLE).strip()

    # Build structured Parts: keep transcript strictly verbatim with zero inline
    # stage directions; pass sustained tone/pacing in `speech_metadata.style`.
    parts = []
    scenes = sb["scenes"]
    for scene in scenes:
        raw_text = scene["narration"].strip()
        text = sanitize_narration(raw_text)
        if text != raw_text:
            print(
                f"[SANITIZED] Scene {scene.get('id', '?')}: stripped stage directions before TTS"
            )
        if not text:
            continue
        style = (scene.get("tts_style") or default_style).strip()
        parts.append(
            types.Part(
                text=text,
                speech_metadata=types.SpeechMetadata(style=style),
            )
        )

    if sb["episode_slug"] != "002-kelly-criterion-why-all-in-breaks":
        from preflight import check

        check(sb)
    if (
        model not in FALLBACK_MODELS
        or not parts
        or sum(len(p.text) for p in parts) > 9600
    ):
        raise ValueError("Unapproved model or script size")
    # Order approved TTS models starting from the requested model.
    candidates = (model, *(m for m in FALLBACK_MODELS if m != model))
    if not args.force:
        for candidate in candidates:
            candidate_digest = budget.fingerprint(parts, candidate, voice, api_version)
            if budget.restore(out_wav, candidate_digest, sb["episode_slug"]):
                return
    if sb["episode_slug"].startswith("002-"):
        raise RuntimeError("Launch is cache only")
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            api_version=api_version, retry_options=types.HttpRetryOptions(attempts=1)
        ),
    )

    digest = budget.fingerprint(parts, model, voice, api_version)
    store, bucket = budget.reserve(digest)
    resp = None
    used_model = model
    last_error = None
    for candidate in candidates:
        try:
            resp = client.models.generate_content(
                model=candidate,
                contents=[types.Content(role="user", parts=parts)],
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name=voice
                            )
                        )
                    ),
                ),
            )
            used_model = candidate
            break
        except (errors.APIError, OSError, TimeoutError) as exc:
            last_error = exc
            print(
                f"[TTS FALLBACK] {candidate} failed ({type(exc).__name__}); trying next approved model"
            )
    if resp is None:
        raise last_error or RuntimeError("All approved TTS models failed")

    used_digest = budget.fingerprint(parts, used_model, voice, api_version)
    inline_data = resp.candidates[0].content.parts[0].inline_data
    tmp = out_wav.with_suffix(".partial")
    write_audio(
        tmp, inline_data.data, mime_type=getattr(inline_data, "mime_type", "") or ""
    )
    store.upload_file(str(tmp), bucket, f"deltaproof/narration/{used_digest}.wav")
    budget.install(tmp, out_wav, used_digest)
    print(f"Generated batched TTS audio ({used_model}, {api_version}): {out_wav}")


if __name__ == "__main__":
    main()
