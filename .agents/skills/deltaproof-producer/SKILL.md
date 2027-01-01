---
name: deltaproof-producer
description: End-to-end automated video producer for DeltaProof (@DeltaProof). Given a single topic prompt, researches verified facts, writes a narration-first storyboard.json, generates Gemini TTS audio, extracts word-level timestamps via faster-whisper, builds bespoke Remotion/Manim scenes, renders 16:9 long-form (>8 min) + native 9:16 Shorts locally or on GitHub Actions, normalizes audio to -14 LUFS, and uploads outputs + manifest.json to Cloudflare R2.
---
# DeltaProof Producer Skill

## Brand & Monetization Guardrails (Non-Negotiable)
- **Channel:** `DeltaProof` (`@DeltaProof`) — Visual Systems, Math & Money Mechanics in neutral **US English** targeting US/UK/CA/AU audiences.
- **YouTube AI / Inauthentic Content Compliance:**
  - Every narration beat MUST have a bespoke visual (chart, equation, payoff matrix, flow diagram, or kinetic callout) — never static slideshows or looped stock clips.
  - **NEVER** roleplay an AI financial advisor, doctor, or lawyer. Explain verifiable math, incentives, history, and algorithms with cited on-screen sources.
  - Vary visual layouts and highlight colors (`#3B82F6` cobalt, `#10B981` emerald, `#F59E0B` amber) across scenes so no two episodes look templated.
- **Viral Retention Rules Baked Into Code:**
  - **0.00s dead-air rule:** First spoken syllable starts within `0.1s` (trimmed automatically by FFmpeg/auto-editor).
  - **Visual beat rule:** At least one visual state change (zoom, curve draw, metric counter, highlight) every `1.5–3.0s`.
  - **Long-form target:** `8–11 minutes` (unlocks mid-roll ads) with a high-curiosity first 30 seconds.
  - **Shorts target:** Extract `2–3` self-contained `30–45s` clips with a 4–7 word hook in the upper safe zone (`y: 220..460` on 1080×1920) and a clean loop ending.

## Deterministic 6-Step Execution Loop
When the user says `Generate a video for DeltaProof: <TOPIC>`:

1. **Research & Fact-Check:**
   - Gather verifiable statistics, equations, and primary source names/URLs for `<TOPIC>`. Never invent numbers.
2. **Author `episodes/<slug>/storyboard.json`:**
   - Follow `schemas/storyboard.schema.json` strictly.
   - Include `metadata` (US-focused title, description with cited sources + SaaS affiliate/GitHub Sponsors slots, tags, upload schedule hint ~12:30 AM IST / 2:00 PM EST), `scenes[]` (16:9 master), and `shorts[]` (2–3 native 9:16 cuts referencing scene ranges + custom upper-zone hook text).
   - Validate against `schemas/storyboard.schema.json`.
3. **Narration-First Audio + Word Alignment:**
   - Run `python3 scripts/generate_tts.py --storyboard episodes/<slug>/storyboard.json` (uses user's free Gemini API TTS batching).
   - Run `python3 scripts/align_audio.py --episode episodes/<slug>` (uses `faster-whisper` to produce `timing.json` with exact word-level start/end timestamps + `captions.srt`).
   - Update scene frame durations from `timing.json` BEFORE rendering so audio and visuals never drift.
4. **Build / Update Code Scenes:**
   - Use `brand/deltaproof-brand-tokens.json` (`#070D19` obsidian, `#3B82F6` cobalt, `#10B981` emerald, `#F59E0B` amber).
   - For math/geometry/curve scenes, generate a Python scene inheriting from `manim_scenes/base_scene.py` and render transparent/dark MP4 clips into `episodes/<slug>/assets/`.
   - Wire `episodes/<slug>/storyboard.json` + `timing.json` into `remotion/src/compositions/DeltaProofEpisode.tsx` (16:9) and `DeltaProofShort.tsx` (9:16).
5. **Render & Post-Process:**
   - **Cloud (default, $0):** Commit `episodes/<slug>/storyboard.json` (and any custom Manim/Remotion scene files), push to public repo, and dispatch `.github/workflows/render-episode.yml`.
   - **Local (Samsung Galaxy Book 2):** Always pass `--concurrency=1` and `VIDEO_CACHE_SIZE_IN_BYTES=2097152000`.
   - Run `python3 scripts/postprocess_ffmpeg.py --episode episodes/<slug>` to enforce `-14 LUFS`, strip leading dead air, and verify streams via `ffprobe`.
6. **Upload to Cloudflare R2:**
   - Run `python3 scripts/upload_to_r2.py --episode episodes/<slug>` to upload `master-16x9.mp4`, `short-*.mp4`, `captions.srt`, and `manifest.json` so the user's existing API scheduler picks it up automatically.
