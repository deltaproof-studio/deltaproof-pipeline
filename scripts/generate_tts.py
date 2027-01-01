"""Modular Gemini API TTS generator (batched to minimize RPD usage).
Swap or extend with your existing optimized Gemini TTS batch script if desired.
"""
import argparse
import json
import os
import wave
from pathlib import Path
from dotenv import load_dotenv


def write_wav(path: Path, pcm_bytes: bytes, sample_rate: int = 24000):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)


def main():
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--storyboard", required=True, help="Path to episode storyboard.json")
    args = parser.parse_args()

    sb_path = Path(args.storyboard)
    episode_dir = sb_path.parent
    sb = json.loads(sb_path.read_text(encoding="utf-8"))

    # Batch all scene narrations into ONE Gemini TTS call separated by clear pauses to conserve RPD
    full_script = "\n\n".join(scene["narration"].strip() for scene in sb["scenes"])
    out_wav = episode_dir / "audio" / "narration.wav"
    out_wav.parent.mkdir(parents=True, exist_ok=True)

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in environment or .env")

    from google import genai
    from google.genai import types

    api_version = os.getenv("GEMINI_API_VERSION", "v1beta")
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(api_version=api_version),
    )
    model = os.getenv("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
    voice = os.getenv("GEMINI_TTS_VOICE", "Charon")

    resp = client.models.generate_content(
        model=model,
        contents=full_script,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
                )
            ),
        ),
    )

    pcm = resp.candidates[0].content.parts[0].inline_data.data
    write_wav(out_wav, pcm)
    print(f"Generated batched TTS audio: {out_wav}")


if __name__ == "__main__":
    main()
