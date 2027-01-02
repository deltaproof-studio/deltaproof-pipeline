<p align="center">
  <img src="brand/deltaproof-banner-2560x1440.png" alt="DeltaProof Banner" width="100%" />
</p>

<h1 align="center">DeltaProof — $0 Automated Code-to-Video Pipeline</h1>

<p align="center">
  <strong>Hidden math, incentives &amp; systems — visualized in code, narrated naturally, QC-gated, and rendered for $0.</strong>
</p>

<p align="center">
  <a href="https://github.com/deltaproof-studio/deltaproof-pipeline/actions/workflows/render-episode.yml"><img src="https://img.shields.io/badge/Render-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white" alt="GitHub Actions" /></a>
  <img src="https://img.shields.io/badge/Audio-Gemini%203.8%20TTS%20%2B%20Whisper-34D399" alt="Gemini 3.8 TTS" />
  <img src="https://img.shields.io/badge/Visuals-Remotion%20%2B%20Canvas%20%2B%20Manim-3B82F6" alt="Visuals" />
  <img src="https://img.shields.io/badge/Loudness--14%20LUFS-0F172A" alt="-14 LUFS" />
  <img src="https://img.shields.io/badge/Infra%20Cost-%240%2Fmo-10B981" alt="$0/mo" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-38BDF8" alt="MIT License" /></a>
</p>

<p align="center">
  <a href="https://youtu.be/TYUJsRWIQV8">Watch Episode #1</a> •
  <a href="https://www.youtube.com/@DeltaProof">YouTube (@DeltaProof)</a> •
  <a href="START_HERE_ANTIGRAVITY.md">Setup Guide</a> •
  <a href="scheduler/SCHEDULER_GUIDE.md">Scheduler Guide</a>
</p>

---

## Why I Built This

Most "AI video pipelines" stitch stock footage onto robotic voiceovers and still cost $30–$100/month.

**DeltaProof** takes the opposite approach: every explainer is **researched with cited sources, simulated and animated directly from code, rendered on free public GitHub Actions runners, verified by automated Audio + Visual QC gates, and scheduled through an isolated YouTube Data API v3 scheduler — for $0/month.**

<p align="center">
  <img src="brand/demo.gif" alt="22-Car Phantom Traffic Jam Simulation Preview" width="84%" />
</p>
<p align="center"><em>Live preview rendered 100% from code — Episode #1: Why Traffic Jams Appear Out of Nowhere</em></p>

---

## Architecture

```mermaid
flowchart LR
  A["Step 0: Topic Discovery<br/>(4 rotating pillars + backlog)"] --> B["Storyboard & Preflight<br/>(Schema + Brand Token Guardrail)"]
  B --> C["Gemini 3.8 TTS (v1beta)<br/>(SHA-256 cached, 1 call/episode)"]
  C --> D["faster-whisper Alignment<br/>+ Audio Auto-Fix & QC Gate"]
  D --> E["Code Renderer<br/>(22-Car Sim / Declarative SVG / Manim)"]
  E --> F["Procedural SFX (-30 dB)<br/>+ FFmpeg -14 LUFS + Frame-0 Cover"]
  F --> G["Blank-Frame QC Gate<br/>(3 midpoint checks per scene)"]
  G --> H["Encrypted R2 State + GitHub Actions<br/>→ Automated YouTube Scheduling"]
```

---

## Key Features & Safety Guardrails

- **Narration-First, Quota-Safe TTS (with Fallback):** Uses `gemini-3.8-flash-tts` on `v1beta` with automatic fallback to `gemini-3.8-flash-lite-tts`, `gemini-3.1-flash-tts`, and `gemini-2.5-flash-tts`, structured `speech_metadata`, a pre-TTS stage-direction sanitizer, a daily reservation cap, and durable SHA-256 caching keyed to the model that succeeded.
- **8-Model Free Gemini Text Routing (`scheduler/routing.py`):** Rotates writing and independent review across 8 free-tier Gemini models (including `gemini-2.5-flash-lite` backup, capped at `18` calls/day), automatically quarantining any model that hits rate limits, timeouts, or bad JSON.
- **US Trending Topic Picker (`scheduler/trends.py`) & Fact Checks (`scheduler/editor.py`):** Matches free public Google Trends US RSS headlines to unused World Bank datasets while locking every chart and number to verified source tables. Includes `check_direction()` to catch contradictory gap-trend narration before rendering.
- **Automated Audio Auto-Fix & Hard QC Gate (`scripts/audit_and_fix_audio.py`):**
  - Detects and silences leaked stage-direction phrases using Whisper word timestamps with 20 ms fade ramps (`0` extra TTS calls).
  - Aborts before rendering if audio is empty, outside `110–220 WPM`, quieter than `-45 dB`, or below `85%` script word coverage.
- **Single Brand Source of Truth (`brand/deltaproof-brand-tokens.json` + `scripts/preflight.py`):**
  - Fails preflight automatically if official brand assets (`deltaproof-logo-800x800.png`, `deltaproof-logo.svg`, `deltaproof-brand-tokens.json`) are missing or if a custom renderer drifts from the studio palette / fakes the logo with plain text.
- **Blank-Frame Visual QC Gate (`scripts/qc_frames.py`):**
  - Extracts 3 samples per scene via `ffmpeg` and fails the workflow if any center canvas renders blank or uniform before uploading to R2.
- **Pure Declarative Visuals + Real Simulations:**
  - `episodes/003-phantom-traffic/` *(Launch Episode #1)*: Original 22-car Intelligent Driver Model phantom traffic simulation rendered at 30 fps with live speed graphs, space-time heatmap, side-by-side counterfactuals, custom covers, and 2 narrated Shorts.
  - `remotion/`: Pure declarative React `<svg>` animated scenes (Kelly curve, 25 deterministic Monte Carlo paths, step-by-step math gauges, variance fans, kinetic karaoke captions).
- **100% Copyright-Free Procedural Audio (`scripts/generate_sfx.py`):** Synthesizes a dark D-minor ambient drone, subtle transition whooshes, and counter ticks in pure Python (`numpy` + `wave`) — zero copyrighted music.
- **Cloud-Automated YouTube-Only Studio (`scheduler/` + `.github/workflows/channel.yml`):**
  - Runs fully on GitHub Actions (`08:43 UTC` daily cron, **no PC required**), using encrypted Cloudflare R2 checkpoints and scoped GitHub Environment secrets (`publisher` and `analytics`).
  - Publishes via the official YouTube Data API v3 (`thumbnails.set`, `captions.insert`, `publishAt` scheduled for **Tue/Fri 2:00 PM ET**, plus **2 narrated Shorts per documentary** = **6 uploads/week**).
  - Companion `private-feedback.yml` workflow (`08:17 UTC` daily) collects private YouTube Analytics into encrypted R2 storage.
  - Never stores OAuth tokens, DBs, or API keys in Git.

---

## $0 Stack Breakdown

| Layer | Tool | Cost |
| :--- | :--- | :--- |
| Cloud Rendering | Public GitHub Actions Runner (4 vCPU, 16 GB RAM) | **$0** |
| Voice Narration | Gemini API Free Tier (`gemini-3.8-flash-tts`, `v1beta`) | **$0** |
| Word Alignment & QC | `faster-whisper` (CPU `int8`) + `ffmpeg` | **$0** |
| Procedural Music/SFX | Python (`numpy` + `wave`) | **$0** |
| Visual Engines | Custom `@napi-rs/canvas` sims, Remotion 4, Manim CE | **$0** |
| Asset Handoff | Cloudflare R2 (Free Tier) | **$0** |
| Publishing | Isolated YouTube Data API v3 Scheduler | **$0** |

---

## Repository Layout

```text
.
├── .agents/skills/
│   ├── deltaproof-bootstrap/   # Automated local + cloud setup skill
│   └── deltaproof-producer/    # Step 0 topic discovery → R2 production loop
├── .github/workflows/
│   ├── channel.yml             # Daily cloud studio (research → TTS → render → YouTube schedule)
│   ├── private-feedback.yml    # Daily private YouTube Analytics collection to encrypted R2
│   └── render-episode.yml      # $0 manual cloud renderer with Audio & Frame QC gates
├── brand/                      # Official logo, SVG master, banner, tokens JSON
├── episodes/
│   ├── 001-why-airlines-are-banks/          # Starter template
│   ├── 002-kelly-criterion-why-all-in-breaks/ # Unpublished pilot (engine dev)
│   └── 003-phantom-traffic/                 # Launch Episode #1 (22-car sim)
├── manim_scenes/               # Pre-styled Manim CE base scene
├── remotion/                   # Declarative SVG animated scenes + captions
├── scheduler/                  # Cloud studio runner, Gemini router, US trends matcher & YouTube scheduler
├── schemas/                    # Strict storyboard JSON schema
├── scripts/                    # Preflight, TTS, Whisper, Audio QC, SFX, Cover, Frame QC, R2
└── topics/                     # Topic memory (published_topics.json) & scored backlog
```

---

## Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com/deltaproof-studio/deltaproof-pipeline.git
   cd deltaproof-pipeline
   ```
2. **Follow the automated setup runbook:** [START_HERE_ANTIGRAVITY.md](START_HERE_ANTIGRAVITY.md)
3. **Render an episode on GitHub Actions (cache-only by default — 0 TTS calls):**
   ```bash
   gh workflow run render-episode.yml \
     -f episode_slug=003-phantom-traffic \
     -f upload_r2=false \
     -f allow_free_tts=false
   ```
4. **Configure the optional YouTube-only scheduler:** [scheduler/SCHEDULER_GUIDE.md](scheduler/SCHEDULER_GUIDE.md)

---

## Setup & Required Services ($0 Tier)

### 1. Google AI Studio — Gemini API
1. Create a free-tier API key at https://aistudio.google.com/apikey.
2. Uses `gemini-3.8-flash-tts` (`gemini-3.8-flash-lite-tts` optional via `GEMINI_TTS_MODEL`) on the **`v1beta`** API (`GEMINI_API_VERSION=v1beta`).
3. Tone/pacing directions go in structured `speech_metadata` — transcripts stay strictly verbatim.

### 2. Cloudflare R2 (Free Tier)
1. Create a bucket (e.g. `deltaproof-queue` or an existing studio bucket) in Cloudflare R2.
2. Create an **Account API Token** scoped to that bucket with **Object Read & Write** permissions.
3. Copy `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, and `R2_BUCKET_NAME` (`R2_PUBLIC_BASE_URL` is optional — defaults to `r2://<bucket>/<key>`).

### 3. GitHub Actions (Free Public Runner)
1. Create a **free GitHub Organization** and keep the rendering repo **public** to get unlimited free Linux runner minutes (4 vCPU, 16 GB RAM, 10 GB cache).
2. Add your secrets via `gh secret set` (never commit `.env`):
   - `GEMINI_API_KEY`
   - `R2_ACCOUNT_ID`
   - `R2_ACCESS_KEY_ID`
   - `R2_SECRET_ACCESS_KEY`
   - `R2_BUCKET_NAME`
   - `R2_PUBLIC_BASE_URL` *(optional)*

### 4. YouTube Data API v3 (Optional Auto-Scheduler)
See [scheduler/SCHEDULER_GUIDE.md](scheduler/SCHEDULER_GUIDE.md) for the 3-minute Desktop OAuth setup and phone verification step (needed for `thumbnails.set`).

---

## Real Gotchas Solved in This Repo

- **`google-genai` defaults to `v1`:** `gemini-3.8-flash-tts` and `speechConfig` require `http_options=types.HttpOptions(api_version="v1beta")`.
- **Gemini 3.8 TTS returns `audio/wav` (`RIFF`):** Do not blindly wrap returned bytes in a second WAV header; inspect `mime_type` / `b"RIFF"` first.
- **Stage directions read aloud:** Even `<short pause>` tags can occasionally leak into narration. Our pre-TTS sanitizer strips stage directions, and `audit_and_fix_audio.py` auto-silences any leaked phrase via Whisper timestamps + 20 ms fades before rendering.
- **`faster-whisper` + PyAV 19 crash:** `av.open(..., metadata_errors="ignore")` broke in PyAV 19. `align_audio.py` decodes audio via `ffmpeg` to 16 kHz mono float32 PCM (bypassing PyAV) and pins `av<17`.
- **Blank Remotion scenes:** Static flex children next to `<AbsoluteFill>` backgrounds or `strokeDasharray` curves can clip in headless Chromium. All Remotion scenes use pure declarative `<svg width={...} height={...} viewBox="...">` with explicit `zIndex` layering.
- **Brand drift across custom renderers:** `scripts/preflight.py` fails automatically if any renderer skips `brand/deltaproof-brand-tokens.json`, omits the official logo, or fakes it with a plain Unicode glyph.

---

## Cost & Quota Guardrails

The default workflow runs **cache-only** (`allow_free_tts=false`). Generating new narration requires explicit opt-in and checks durable storage first so visual tweaks never burn TTS quota. Storage, credentials, local SQLite databases, and OAuth tokens are strictly excluded from Git via `.gitignore`.

### Scope & Limitations
- **Free-tier limits apply:** Gemini API TTS and Cloudflare R2 usage stay `$0` only within each provider's free tier; monitor your quota dashboards if producing high volume.
- **No generative video/image dependency:** Visuals are rendered strictly from deterministic code (simulations, SVG charts, Manim) — zero paid stock or video generation APIs.
- **Separation of concerns:** GitHub Actions runs both production/scheduling (`channel.yml`, `publisher` environment) and private analytics collection (`private-feedback.yml`, `analytics` environment) using scoped, encrypted secrets and single-writer R2 checkpoints — no local PC required.

## Contributing & License

Issues, simulation ideas, and PRs improving rendering speed, Manim scenes, or QC checks are welcome! If this architecture helps you build your own code-to-video pipeline, consider giving the repo a ⭐.

Released under the [MIT License](LICENSE).
