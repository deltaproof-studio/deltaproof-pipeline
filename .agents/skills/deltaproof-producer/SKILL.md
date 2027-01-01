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
- **Single Brand Source of Truth (Enforced by `scripts/preflight.py`):**
  - ALWAYS load colors/specs from `brand/deltaproof-brand-tokens.json` — never hardcode drifted palettes.
  - ALWAYS render the official **`brand/deltaproof-logo-800x800.png`** or **`brand/deltaproof-logo.svg`** mark in thumbnails, intros, outros, and video headers — **NEVER** fake the logo with a plain text `'Δ DELTAPROOF'` glyph.
- **YouTube AI / Inauthentic Content Compliance:**
  - Every narration beat MUST have a bespoke visual (chart, equation, payoff matrix, flow diagram, or kinetic callout) — never static slideshows or looped stock clips.
  - **NEVER** roleplay an AI financial advisor, doctor, or lawyer. Explain verifiable math, incentives, history, and algorithms with cited on-screen sources.
  - Vary visual layouts and highlight colors (`#3B82F6` cobalt, `#10B981` emerald, `#F59E0B` amber) across scenes so no two episodes look templated.
- **Viral Retention Rules Baked Into Code:**
  - Open with a concrete puzzle. Show its payoff before asking for a subscription. Save a specific unanswered question for the last beat.
  - Target 8–10 minutes only for stories with enough evidence. Budget 1,150–1,350 spoken words and no more than 9,500 characters for one batched voice request. A shorter demonstration is preferable to padding.
  - Write two self-contained 35–45 second Shorts as complete scenes within the main script. Give each a distinct hook, setup and payoff. Aim for 85–100 spoken words each. Avoid referring to earlier chapters in these scenes.
  - Keep the important graphics away from the top hook, bottom captions and right-side phone controls. Use deterministic SVG animation, word-aligned shots, short captions and original sound design.
  - Check multiple frames in each scene and each vertical cut. Verify all numbers, units and chart labels against the calculations.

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
     - `title`, `angle`, `pillar`, `hook_short`, `rpm_score`, `visual_score`, `hook_score`, `policy_score`, `total_score`, `sources`, and `status` (`candidate`, `in_progress`, `rendered`, `scheduled` or `published`).
   - Save the top 5 into `topics/backlog.json` (preserving any older unused candidates if helpful, or replacing stale candidates cleanly) and update `last_researched_at`.
4. **Auto-select & proceed immediately:**
   - Automatically pick the **#1 highest-scoring unused topic** (preferring pillar rotation and requiring `policy_score >= 9`).
   - Mark that entry `status: "in_progress"` in `topics/backlog.json`.
   - Do **NOT** pause or wait for topic approval — proceed directly into Steps 1–6.

### Produce and review

1. Verify two or more reliable sources. Reproduce every numerical example independently. State the assumptions. Treat rankings as editorial estimates. Compare past results in the local release database when available. Never commit private analytics.
2. Write episodes/<slug>/storyboard.json with a unique, complete US English title and description for the master and for each Short. Cite sources. Include relevant hashtags. Set art_direction and thumbnail_text at the top level. Use short-01 and short-02 as IDs and reference actual complete scene IDs. Leave out unverified sponsor and affiliate links.
3. Build original episode-specific visuals for both Remotion compositions. The initial AnimatedScenes charts are specific to the Kelly story. Do not use them for other topics. Implement and route new visuals with an episode-specific identifier. Produce custom cover.png (1280×720) and cover-vertical.png (1080×1920) in the episode folder. Verify silent frames and covers before spending any voice quota.
4. Run scripts/preflight.py SLUG with the project interpreter and run npx --no-install tsc --noEmit inside remotion. Commit only reviewed public files. Dispatch the public render-episode.yml workflow on main with upload_r2=true. For an approved new script only, allow_free_tts=true permits one batched request on a cache miss. Every correction defaults to cache only. Never enable billing or switch credentials to evade limits.
5. Watch the build to completion. Keep failed renders out of the queue. Treat R2 delivery as rendered. Record the used angle in topic memory. A technical failure should resume the same episode.
6. Follow scheduler/SCHEDULER_GUIDE.md. Run sync-r2 and plan, then review the exact package. Verify the master, each Short, sources, voice, captions, cuts, visual legibility, hooks and packaging. Accept only the exact reviewed digest. Run cycle. Mark scheduled only when the YouTube API confirms publishAt. Use published only when YouTube reports public visibility. Feed verified results into the next selection.
7. Open-source growth loop: every shipped simulation episode runs `scripts/generate_promo_kit.py` to output a 15-second native promo clip (`renders/promo-15s.mp4`) and tailored LinkedIn/Reddit/HN drafts (`renders/social_posts.md`) pointing back to `https://github.com/deltaproof-studio/deltaproof-pipeline` and `@DeltaProof`. Surface both in the final episode report so each launch compounds YouTube views and GitHub stars.
