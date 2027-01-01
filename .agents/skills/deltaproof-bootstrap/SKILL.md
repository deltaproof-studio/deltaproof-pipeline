---
name: deltaproof-bootstrap
description: Automates full local and cloud setup for the DeltaProof $0 code-to-video YouTube pipeline, including installing community agent skills, opening GitHub/AI Studio/Cloudflare R2 pages for token generation, syncing GitHub Secrets, and running preflight verification.
---
# DeltaProof Automated Bootstrap Skill

## When to Trigger
Trigger whenever the user asks to set up, initialize, or verify the `deltaproof-starter-kit` workspace.

## Execution Protocol
1. Read `START_HERE_ANTIGRAVITY.md` completely.
2. Run `python3 scripts/preflight_check.py` first and report missing binaries (Node 20+, Python 3.10+, FFmpeg, `gh`).
3. Install Python venv + `requirements.txt` and `remotion/` npm packages automatically.
4. Install external skills (`WyattBlue/auto-editor`, `kajisho5/ffmpeg-skill`, `Yusuke710/manim-skill`) into `.agents/skills/` without asking for confirmation on read-only fetches.
5. For browser setup (GitHub free Organization + Public repo `deltaproof-pipeline`, Google AI Studio API key, Cloudflare R2 token):
   - Navigate directly to the exact settings/token URLs listed in `START_HERE_ANTIGRAVITY.md`.
   - Pause cleanly at each `[HUMAN ACTION]` step so the user only logs in, clicks **Generate/Copy**, and pastes into `.env`.
   - Never ask the user to paste passwords in chat; never print secret values to logs.
6. Push `.env` keys to GitHub Secrets using `gh secret set -f .env --repo <ORG>/deltaproof-pipeline`.
7. Verify `episodes/001-why-airlines-are-banks/storyboard.json` validates against `schemas/storyboard.schema.json` and confirm the pipeline is ready for `deltaproof-producer`.
