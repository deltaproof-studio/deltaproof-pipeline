# DeltaProof YouTube-Only Scheduler Guide

Isolated Direct API scheduler strictly for **`@DeltaProof`** (separate SQLite DB `scheduler/deltaproof_scheduler.db`, completely isolated from `upanishad-studio`, `datakibaate`, and `lafda-studio`).

## One-Time Setup (3 minutes)
1. Install scheduler dependencies into `.venv`:
   ```powershell
   .venv\Scripts\python.exe -m pip install -r scheduler\requirements-scheduler.txt
   ```
2. In **Google Cloud Console** (under your `@DeltaProof` **Manager** account):
   - Enable **YouTube Data API v3**
   - Create an **OAuth 2.0 Client ID** (Application type: **Desktop app**)
   - Save the downloaded JSON as: `scheduler/secrets/client_secrets.json` *(gitignored!)*
3. Verify phone number in **YouTube Studio → Settings → Channel → Feature eligibility → Intermediate features** so `thumbnails.set` is unlocked.
4. Authenticate once:
   ```powershell
   .venv\Scripts\python.exe scheduler\youtube_scheduler.py auth
   ```

## Daily Usage
```powershell
# 1. Pull completed episodes from Cloudflare R2 manifests
.venv\Scripts\python.exe scheduler\youtube_scheduler.py sync-r2

# 2. Assign Tue/Fri 2:00 PM EST (12:30 AM IST next day) + staggered Shorts slots
.venv\Scripts\python.exe scheduler\youtube_scheduler.py plan

# 3. Preview safely (no uploads)
.venv\Scripts\python.exe scheduler\youtube_scheduler.py publish

# 4. Upload & schedule live via official YouTube Data API v3
.venv\Scripts\python.exe scheduler\youtube_scheduler.py publish --live
```

Or double-click **`scheduler\Schedule-DeltaProof.cmd`** anytime to inspect status.
