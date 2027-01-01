"""Modular Gemini 3.8 TTS generator (batched to minimize RPD usage).

Uses Gemini 3.8 Flash TTS (`gemini-3.8-flash-tts`) by default on the required
`v1beta` API, with `gemini-3.8-flash-lite-tts` available via GEMINI_TTS_MODEL.
Narration tone/pacing is passed via structured `speech_metadata` on each Part
rather than inline text directions.
"""
import argparse
import json
import os
import wave
from pathlib import Path
from dotenv import load_dotenv


DEFAULT_MODEL = "gemini-3.8-flash-tts"
DEFAULT_API_VERSION = "v1beta"
DEFAULT_VOICE = "Charon"
DEFAULT_STYLE = (
    "Calm, crisp, authoritative neutral US English documentary narrator. "
    "Measured pace, clear articulation of numbers and formulas, engaging without hype."
)


def write_audio(path: Path, audio_bytes: bytes, mime_type: str = "", sample_rate: int = 24000):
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
    parser.add_argument("--storyboard", required=True, help="Path to episode storyboard.json")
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
    from google.genai import types

    api_version = os.getenv("GEMINI_API_VERSION", DEFAULT_API_VERSION)
    model = os.getenv("GEMINI_TTS_MODEL", DEFAULT_MODEL)
    voice = os.getenv("GEMINI_TTS_VOICE", DEFAULT_VOICE)
    default_style = os.getenv("GEMINI_TTS_STYLE", DEFAULT_STYLE).strip()

    # Build structured Parts: keep transcript strictly verbatim and pass
    # sustained tone/pacing directions in `speech_metadata.style`.
    parts = []
    scenes = sb["scenes"]
    for idx, scene in enumerate(scenes):
        text = scene["narration"].strip()
        if idx < len(scenes) - 1:
            text = f"{text} <short pause>"
        style = (scene.get("tts_style") or default_style).strip()
        parts.append(
            types.Part(
                text=text,
                speech_metadata=types.SpeechMetadata(style=style),
            )
        )

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(api_version=api_version),
    )

    resp = client.models.generate_content(
        model=model,
        contents=[types.Content(role="user", parts=parts)],
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
                )
            ),
        ),
    )

    inline_data = resp.candidates[0].content.parts[0].inline_data
    write_audio(out_wav, inline_data.data, mime_type=getattr(inline_data, "mime_type", "") or "")
    print(f"Generated batched TTS audio ({model}, {api_version}): {out_wav}")


if __name__ == "__main__":
    main()
