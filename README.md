# DeltaProof — Automated $0 Code-to-Video Pipeline

## Production

The producer researches and writes each episode. See [.agents/skills/deltaproof-producer/SKILL.md](.agents/skills/deltaproof-producer/SKILL.md) and the [release guide](scheduler/SCHEDULER_GUIDE.md). The render workflow alone does not commission new stories. Recurring production and release checks run separately on the publishing computer.

Use a public standard runner, an unbilled Gemini project and Standard R2 storage. The default workflow is cache only. A new narration requires explicit enablement and a conditional reservation, limited to one attempt per Pacific day for DeltaProof. The other channels may still consume project quota. This does not detect account billing changes. Storage writes stop near 7 billion bytes in the configured bucket. Other buckets and request totals are outside this check.


Automated, narration-first YouTube production pipeline for **DeltaProof (`@DeltaProof`)** built on **Remotion**, **Manim CE**, **Gemini API TTS**, **faster-whisper**, **FFmpeg**, **Public GitHub Actions**, and **Cloudflare R2**.

## Quick Start
1. Unzip this folder and open it in **Antigravity**.
2. Prompt Antigravity:
   > `Follow START_HERE_ANTIGRAVITY.md and set up DeltaProof end-to-end.`
3. Once setup finishes, let DeltaProof autonomously research, score, pick, and produce its next episode with one prompt:
   > `Generate next video for DeltaProof`
   Or override with a specific topic anytime:
   > `Generate a video for DeltaProof: Why 1% Better Every Day Breaks in Real Life`

## Repository Layout
- `.agents/skills/deltaproof-bootstrap/SKILL.md` — Automated environment & browser setup skill.
- `.agents/skills/deltaproof-producer/SKILL.md` — Autonomous Step 0 topic discovery + end-to-end script → TTS → word alignment → Remotion/Manim → FFmpeg → Cloudflare R2 skill.
- `topics/published_topics.json` — Topic memory preventing duplicate topics/angles and tracking pillar rotation.
- `topics/backlog.json` — Scored candidate topic backlog (`title`, `angle`, `pillar`, `hook_short`, `rpm_score`, `visual_score`, `sources`, `status`).
- `brand/` — Verified DeltaProof 800×800 logo, 2560×1440 banner, 150×150 watermark, SVG master, and `deltaproof-brand-tokens.json`.
- `schemas/storyboard.schema.json` — Strict JSON contract shared by 16:9 long-form and 9:16 Shorts compositions.
- `episodes/001-why-airlines-are-banks/storyboard.json` — Starter example only. The Kelly experiment is the first production episode.
- `remotion/` — Pre-configured Remotion 4.x project (`concurrency=1` + 2 GB cache cap for 8 GB RAM safety).
- `manim_scenes/` — Pre-styled DeltaProof Manim CE base scene.
- `scripts/` — Preflight check, Gemini TTS wrapper, `faster-whisper` word aligner, FFmpeg `-14 LUFS` post-processor, and Cloudflare R2 uploader.
- `.github/workflows/render-episode.yml` — $0 cloud renderer on public GitHub Actions (4 vCPU, 16 GB RAM).
