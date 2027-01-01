# Antigravity Automated Setup Runbook — DeltaProof

> **User instruction:** Unzip `deltaproof-starter-kit.zip`, open this folder in Antigravity, and tell Antigravity:
> **`Follow START_HERE_ANTIGRAVITY.md and set up DeltaProof end-to-end.`**

## Operating Contract for Antigravity
You are setting up the **$0 automated code-to-video pipeline** for the YouTube channel **DeltaProof (`@DeltaProof`)**.
- **Automate everything possible** via terminal commands, file edits, and browser navigation.
- **NEVER ask the user to type passwords into chat** and **NEVER hardcode or commit API keys/secrets** into any tracked file.
- **Pause ONLY at explicit `[HUMAN ACTION]` checkpoints** where the user must log in, click "Generate Token", or paste a secret into `.env` or GitHub Secrets.

---

## Phase 1 — Local Preflight & Dependency Setup (Fully Automated)
1. Run `python3 scripts/preflight_check.py` to inspect OS, RAM (Samsung Galaxy Book 2 8 GB vs 16 GB), Node.js (v20+), Python (3.10+), FFmpeg, and GitHub CLI (`gh`).
2. Copy `.env.example` to `.env` if `.env` does not exist.
3. Install Python dependencies in a virtual environment:
   ```bash
   python3 -m venv .venv
   # Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. Install Remotion dependencies:
   ```bash
   cd remotion && npm install && cd ..
   ```
5. Install external open-source agent skills into `.agents/skills/`:
   - `npx skills add WyattBlue/auto-editor` (or install `auto-editor` via pip)
   - Clone or fetch `SKILL.md` from:
     - `https://github.com/kajisho5/ffmpeg-skill` (deterministic FFmpeg + `-14 LUFS` + `ffprobe` QC)
     - `https://github.com/Yusuke710/manim-skill` (Manim narration-first skill)
     - `https://github.com/heygen-com/hyperframes` (optional HTML/GSAP blocks via `npx skills add heygen-com/hyperframes`)

---

## Phase 2 — Browser-Assisted Cloud & Token Setup (Automated Navigation + Minimal Clicks)
Open the following URLs in the browser one by one. Navigate to the exact creation page and pause only when the user needs to sign in or click **Generate / Copy**:

### Step 2A: Free GitHub Organization + Public Rendering Repo ($0 Unlimited Actions)
1. Check if `gh auth status` is logged in. If not, run `gh auth login --web` and pause at `[HUMAN ACTION]` for browser approval.
2. Open `https://github.com/account/organizations/new?plan=free` in the browser to create a **Free GitHub Organization** (e.g., `deltaproof-studio`) under the user's existing GitHub account *(do NOT create a duplicate free personal GitHub account)*.
3. Create a **Public** repository named `deltaproof-pipeline` inside that org (public repos get unlimited free 4 vCPU / 16 GB RAM Linux GitHub Actions minutes).
4. Initialize git locally, verify `.gitignore` excludes `.env`, and push this starter kit to `deltaproof-pipeline`.

### Step 2B: Gemini API Key (Google AI Studio)
1. Open `https://aistudio.google.com/apikey` in the browser.
2. `[HUMAN ACTION]`: Ask the user to click **Create API key** (or copy their existing Gemini API key) and paste it into `.env` as `GEMINI_API_KEY=...`.

### Step 2C: Cloudflare R2 API Token (Connects to User's Existing Scheduler)
1. Open `https://dash.cloudflare.com/` → **R2 Object Storage** → **Manage R2 API Tokens**.
2. `[HUMAN ACTION]`: Ask the user to select/confirm their existing R2 bucket and copy:
   - `R2_ACCOUNT_ID`
   - `R2_ACCESS_KEY_ID`
   - `R2_SECRET_ACCESS_KEY`
   - `R2_BUCKET_NAME`
   - `R2_PUBLIC_BASE_URL` (optional custom domain or R2.dev URL)
   into `.env`.

### Step 2D: Push Secrets to GitHub Actions Automatically
Once `.env` is populated, sync all 6 secrets straight to the public GitHub repo using `gh` (never echoing secret values to stdout):
```bash
gh secret set -f .env --repo <ORG>/deltaproof-pipeline
```
Verify secrets exist via `gh secret list --repo <ORG>/deltaproof-pipeline`.

---

## Phase 3 — Smoke Test & First Render Verification
1. Validate the included Episode 1 storyboard:
   ```bash
   python3 -c "import json, jsonschema; jsonschema.validate(json.load(open('episodes/001-why-airlines-are-banks/storyboard.json')), json.load(open('schemas/storyboard.schema.json'))); print('STORYBOARD VALID')"
   ```
2. Trigger a dry-run or full cloud render on GitHub Actions:
   ```bash
   gh workflow run render-episode.yml --repo <ORG>/deltaproof-pipeline -f episode_slug=001-why-airlines-are-banks -f upload_r2=false
   ```
   Or test a 5-second local Remotion preview on the Galaxy Book 2 with `--concurrency=1`.
3. Confirm `.agents/skills/deltaproof-producer/SKILL.md` is loaded and ready.

---

## Daily Usage (After Setup)
Simply type in Antigravity:
> **`Generate a video for DeltaProof: <your topic>`**
