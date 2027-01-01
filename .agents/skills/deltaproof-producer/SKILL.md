---
name: deltaproof-producer
description: End-to-end automated video producer for DeltaProof (@DeltaProof). Supports zero-topic autonomous discovery ("Generate next video for DeltaProof") and explicit topic overrides ("Generate a video for DeltaProof: <topic>"). Researches verified facts, writes a narration-first storyboard.json, generates Gemini TTS audio, extracts word-level timestamps via faster-whisper, builds bespoke Remotion/Manim scenes, renders 16:9 long-form (>8 min) + native 9:16 Shorts locally or on GitHub Actions, normalizes audio to -14 LUFS, and uploads outputs + manifest.json to Cloudflare R2.
---
# DeltaProof Producer Skill

## Triggers
- **Autonomous mode (no topic supplied):** `Generate next video for DeltaProof`
  - Runs **Step 0 — Autonomous Topic Discovery & Selection**, auto-picks the #1 highest-scoring unused topic without waiting for approval, and proceeds straight through **Steps 1–6**.
- **Explicit topic override:** `Generate a video for DeltaProof: <TOPIC>`
  - Skips Step 0 research/selection (still checks `topics/published_topics.json` to avoid repeating an identical angle), then executes **Steps 1–6**.

## Brand & Monetization Guardrails (Non-Negotiable)
- **Channel:** `DeltaProof` (`@DeltaProof`) — Visual Systems, Math & Money Mechanics in neutral **US English** targeting US/UK/CA/AU audiences.
- **YouTube AI / Inauthentic Content Compliance:**
  - Every narration beat MUST have a bespoke visual (chart, equation, payoff matrix, flow diagram, or kinetic callout) — never static slideshows or looped stock clips.
  - **NEVER** roleplay an AI financial advisor, doctor, or lawyer. Explain verifiable math, incentives, history, and algorithms with cited on-screen sources.
  - Vary visual layouts and highlight colors (`#3B82F6` cobalt, `#10B981` emerald, `#F59E0B` amber) across scenes so no two episodes look templated.
- **Viral Retention Rules Baked Into Code:**
  - **0.00s dead-air rule:** First spoken syllable starts within `0.1s` (trimmed automatically by FFmpeg/auto-editor).
  - **Visual beat rule:** At least one visual state change (zoom, curve draw, metric counter, highlight, parallax drift, word-synced caption) every `1.5–3.0s` — the screen is **never** static for more than 3 seconds.
  - **Long-form target:** **`8–10 minutes`** (`~1,200–1,500 spoken words` across `10–14 distinct animated scenes`, unlocking mid-roll ads) with a high-curiosity first 30 seconds and a 2s animated DeltaProof intro/outro.
  - **Shorts target:** Output **`2–3` standalone `35–45s` native 9:16 Shorts** with animated charts/curves, a 4–7 word hook in the upper safe zone, and word-by-word kinetic karaoke captions.
  - **Bespoke visuals rule:** Every episode MUST use **pure declarative React `<svg width={...} height={...} viewBox="...">`** computed deterministically from `useCurrentFrame()` (no `<canvas>`, no `useEffect`, no `requestAnimationFrame`, no `strokeDasharray` clipping). Add subtle camera zoom (`1.0 → 1.055`) and explicit `zIndex` layering (`ParallaxGrid` `0`, visuals `1`, chrome `5`, captions `10`).
  - **Audio polish rule:** Generate a 100% copyright-free procedural ambient synth bed + subtle scene-transition whooshes + counter ticks via `scripts/generate_sfx.py`, mixed at `-30 dB` under narration and normalized to `-14 LUFS` in `scripts/postprocess_ffmpeg.py`.
  - **Thumbnail & Frame-0 rule:** Generate `1280×720` `thumbnail.png` + `1080×1920` `thumbnail-short.png` via `scripts/generate_thumbnail.py`. Prepend Frame 0 (1/30s, silent) to both MP4s AND upload standalone `thumbnail.png` to R2 with a top-level `thumbnail` entry in `manifest.json` for `thumbnails.set`.
  - **Blank-frame QC gate:** Always run `scripts/qc_frames.py` before R2 upload; abort the workflow if any scene midpoint JPEG fails center-canvas luminance stddev QC.

## Deterministic 7-Step Execution Loop (Step 0 + Steps 1–6)

### Step 0 — Autonomous Topic Discovery & Selection (Zero-Topic Mode)
When the user says `Generate next video for DeltaProof` (no topic provided):
1. **Load memory & enforce pillar rotation:**
   - Read `topics/published_topics.json`, `topics/backlog.json`, and existing folder names under `episodes/`.
   - Never repeat a previously covered topic, slug, or core angle.
   - Check the pillar of the most recently published episode and prioritize rotating across the four core pillars:
     1. `Money & Economic Mechanics`
     2. `Math & Probability Paradoxes`
     3. `Game Theory & Incentives`
     4. `AI & Tech Systems`
2. **Research live trends (US/UK/CA/AU audience):**
   - Search live web, YouTube, Hacker News, and tech/finance discussions for timely, evergreen-friendly systems questions in neutral **US English** with strong Tier-1 advertiser interest.
3. **Generate & score 5 concrete candidate ideas:**
   - Score each candidate `1–10` on all four dimensions:
     - `rpm_score` — US/Tier-1 advertiser RPM potential
     - `visual_score` — bespoke Manim/Remotion visual wow-factor (curves, payoff matrices, simulations, flow diagrams)
     - `hook_score` — 3-second Shorts hookability and curiosity gap
     - `policy_score` — 100% YouTube Inauthentic-Content & AI-persona policy safety (strictly verifiable math/systems mechanics — never personal financial, medical, or legal advice)
   - Store each candidate with:
     - `title`, `angle`, `pillar`, `hook_short`, `rpm_score`, `visual_score`, `hook_score`, `policy_score`, `total_score`, `sources`, and `status` (`candidate`, `in_progress`, or `published`).
   - Save the top 5 into `topics/backlog.json` (preserving any older unused candidates if helpful, or replacing stale candidates cleanly) and update `last_researched_at`.
4. **Auto-select & proceed immediately:**
   - Automatically pick the **#1 highest-scoring unused topic** (preferring pillar rotation and requiring `policy_score >= 9`).
   - Mark that entry `status: "in_progress"` in `topics/backlog.json`.
   - Do **NOT** pause or wait for topic approval — proceed directly into Steps 1–6.
   - Once the episode is successfully produced/uploaded, set its backlog entry to `status: "published"` and append a record (`episode_slug`, `title`, `angle`, `pillar`, `status`, `published_at`) to `topics/published_topics.json`.

### Step 1 — Research & Fact-Check
- Gather verifiable statistics, equations, and primary source names/URLs for the selected `<TOPIC>`. Never invent numbers.

### Step 2 — Author `episodes/<slug>/storyboard.json`
- Follow `schemas/storyboard.schema.json` strictly.
- Include `metadata` (US-focused title, description with cited sources + SaaS affiliate/GitHub Sponsors slots, tags, upload schedule hint ~12:30 AM IST / 2:00 PM EST), `scenes[]` (16:9 master), and `shorts[]` (2–3 native 9:16 cuts referencing scene ranges + custom upper-zone hook text).
- Validate against `schemas/storyboard.schema.json`.

### Step 3 — Narration-First Audio + Word Alignment
- Run `python3 scripts/generate_tts.py --storyboard episodes/<slug>/storyboard.json` (uses user's free Gemini API TTS batching).
- Run `python3 scripts/align_audio.py --episode episodes/<slug>` (uses `faster-whisper` to produce `timing.json` with exact word-level start/end timestamps + `captions.srt`).
- Update scene frame durations from `timing.json` BEFORE rendering so audio and visuals never drift.

### Step 4 — Build / Update Code Scenes
- Use `brand/deltaproof-brand-tokens.json` (`#070D19` obsidian, `#3B82F6` cobalt, `#10B981` emerald, `#F59E0B` amber).
- For math/geometry/curve scenes, generate a Python scene inheriting from `manim_scenes/base_scene.py` and render transparent/dark MP4 clips into `episodes/<slug>/assets/`.
- Wire `episodes/<slug>/storyboard.json` + `timing.json` into `remotion/src/compositions/DeltaProofEpisode.tsx` (16:9) and `DeltaProofShort.tsx` (9:16).

### Step 5 — Render & Post-Process
- **Cloud (default, $0):** Commit `episodes/<slug>/storyboard.json` (and any custom Manim/Remotion scene files), push to public repo, and dispatch `.github/workflows/render-episode.yml`.
- **Local (Samsung Galaxy Book 2):** Always pass `--concurrency=1` and `VIDEO_CACHE_SIZE_IN_BYTES=2097152000`.
- Run `python3 scripts/postprocess_ffmpeg.py --episode episodes/<slug>` to enforce `-14 LUFS`, strip leading dead air, and verify streams via `ffprobe`.

### Step 6 — Upload to Cloudflare R2 & Update Topic Memory
- Run `python3 scripts/upload_to_r2.py --episode episodes/<slug>` to upload `master-16x9.mp4`, `short-*.mp4`, `captions.srt`, and `manifest.json` so the user's existing API scheduler picks it up automatically.
- Update `topics/backlog.json` (`status: "published"`) and append the finished episode to `topics/published_topics.json` so future autonomous runs never repeat it.
