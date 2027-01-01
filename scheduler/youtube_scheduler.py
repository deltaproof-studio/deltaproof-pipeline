"""Dedicated, isolated YouTube-only Direct API Scheduler for DeltaProof (@DeltaProof).

Mirrors the safety and isolation standards of upanishad-scheduler:
- Isolated SQLite database: scheduler/deltaproof_scheduler.db
- Official YouTube Data API v3 only (no automation scraping, no other studios)
- Never commits or prints secrets (OAuth files live under gitignored scheduler/secrets/)
- Dry-run preview is separated from live upload (`publish --dry-run` vs `publish --live`)

Release schedule defaults (US/Tier-1 audience):
- Long-form: Tuesday & Friday @ 2:00 PM EST (19:00 UTC / 12:30 AM IST next day)
- Shorts: Staggered +24h and +72h after parent long-form release @ 2:00 PM EST
"""
import argparse
import datetime as dt
import json
import os
import sqlite3
from pathlib import Path

import boto3
from dotenv import load_dotenv


SCHEDULER_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCHEDULER_DIR.parent
DB_PATH = SCHEDULER_DIR / "deltaproof_scheduler.db"
SECRETS_DIR = SCHEDULER_DIR / "secrets"
CLIENT_SECRETS = SECRETS_DIR / "client_secrets.json"
TOKEN_FILE = SECRETS_DIR / "youtube_token.json"
DOWNLOADS_DIR = SCHEDULER_DIR / "downloads"

YT_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def connect_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS releases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            episode_slug TEXT NOT NULL,
            asset_file TEXT NOT NULL,
            asset_kind TEXT NOT NULL,
            r2_key TEXT NOT NULL,
            thumbnail_key TEXT,
            captions_key TEXT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            tags_json TEXT NOT NULL,
            scheduled_utc TEXT,
            status TEXT NOT NULL DEFAULT 'queued',
            youtube_video_id TEXT,
            last_error TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(episode_slug, asset_file)
        )
        """
    )
    conn.commit()
    return conn


def get_r2_client():
    load_dotenv(REPO_ROOT / ".env")
    account_id = os.environ["R2_ACCOUNT_ID"]
    bucket = os.environ["R2_BUCKET_NAME"]
    prefix = os.getenv("R2_PREFIX", "deltaproof/episodes").strip("/")
    s3 = boto3.client(
        "s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
    )
    return s3, bucket, prefix


def cmd_sync_r2(_args):
    conn = connect_db()
    s3, bucket, prefix = get_r2_client()
    resp = s3.list_objects_v2(Bucket=bucket, Prefix=f"{prefix}/")
    contents = resp.get("Contents", [])
    manifests = [o["Key"] for o in contents if o["Key"].endswith("/manifest.json")]
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    imported = 0

    for m_key in sorted(manifests):
        raw = s3.get_object(Bucket=bucket, Key=m_key)["Body"].read().decode("utf-8")
        manifest = json.loads(raw)
        slug = manifest["episode_slug"]
        meta = manifest["metadata"]
        assets = {a["file"]: a["key"] for a in manifest.get("assets", [])}
        thumb_key = (manifest.get("thumbnail") or {}).get("key") or assets.get("thumbnail.png")
        captions_key = assets.get("captions.srt")

        for fname, r2_key in sorted(assets.items()):
            if not fname.endswith(".mp4"):
                continue
            is_short = fname.startswith("short-")
            kind = "short" if is_short else "long"
            base_title = meta["title"]
            if is_short:
                short_title = f"{base_title[:78]} #Shorts"
                desc = (
                    f"{meta['description'].splitlines()[0]}\n\n"
                    f"Full visual breakdown on @DeltaProof.\n\n"
                    f"#DeltaProof #Shorts #MathExplained #Probability"
                )
            else:
                short_title = base_title[:100]
                desc = meta["description"]

            cur = conn.execute(
                """
                INSERT OR IGNORE INTO releases
                (episode_slug, asset_file, asset_kind, r2_key, thumbnail_key, captions_key,
                 title, description, tags_json, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'queued', ?, ?)
                """,
                (
                    slug,
                    fname,
                    kind,
                    r2_key,
                    thumb_key if not is_short else None,
                    captions_key if not is_short else None,
                    short_title,
                    desc,
                    json.dumps(meta.get("tags", [])),
                    now,
                    now,
                ),
            )
            if cur.rowcount:
                imported += 1
                print(f"[IMPORTED] {slug} / {fname} ({kind})")
    conn.commit()
    print(f"Sync complete. Found {len(manifests)} manifest(s), imported {imported} new release(s).")


def next_tue_or_fri_19utc(after: dt.datetime) -> dt.datetime:
    d = after.date()
    while True:
        cand = dt.datetime(d.year, d.month, d.day, 19, 0, 0, tzinfo=dt.timezone.utc)
        # Tuesday = 1, Friday = 4
        if cand > after and cand.weekday() in (1, 4):
            return cand
        d += dt.timedelta(days=1)


def cmd_plan(_args):
    conn = connect_db()
    rows = conn.execute(
        "SELECT * FROM releases WHERE status = 'queued' ORDER BY episode_slug, CASE asset_kind WHEN 'long' THEN 0 ELSE 1 END, asset_file"
    ).fetchall()
    if not rows:
        print("No queued releases to plan.")
        return

    latest_row = conn.execute("SELECT MAX(scheduled_utc) AS m FROM releases WHERE scheduled_utc IS NOT NULL").fetchone()
    anchor = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)
    if latest_row and latest_row["m"]:
        prev = dt.datetime.fromisoformat(latest_row["m"].replace("Z", "+00:00"))
        if prev > anchor:
            anchor = prev + dt.timedelta(days=1)

    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    parent_times: dict[str, dt.datetime] = {}

    for row in rows:
        slug = row["episode_slug"]
        if row["asset_kind"] == "long":
            slot = next_tue_or_fri_19utc(anchor)
            parent_times[slug] = slot
            anchor = slot + dt.timedelta(days=1)
        else:
            base = parent_times.get(slug) or next_tue_or_fri_19utc(anchor)
            idx = 1
            if "02" in row["asset_file"]:
                idx = 3
            elif "03" in row["asset_file"]:
                idx = 5
            slot = base + dt.timedelta(days=idx)

        slot_iso = slot.strftime("%Y-%m-%dT%H:%M:%SZ")
        conn.execute(
            "UPDATE releases SET scheduled_utc = ?, status = 'planned', updated_at = ? WHERE id = ?",
            (slot_iso, now_iso, row["id"]),
        )
        ist = (slot + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M IST")
        print(f"[PLANNED] #{row['id']} {slug}/{row['asset_file']} -> {slot_iso} ({ist})")

    conn.commit()


def cmd_status(_args):
    conn = connect_db()
    rows = conn.execute("SELECT * FROM releases ORDER BY id").fetchall()
    if not rows:
        print("Scheduler DB is empty. Run: python scheduler/youtube_scheduler.py sync-r2")
        return
    print(f"=== DeltaProof YouTube Scheduler ({DB_PATH.name}) ===")
    for r in rows:
        vid = r["youtube_video_id"] or "-"
        when = r["scheduled_utc"] or "unscheduled"
        print(f"  #{r['id']:02d} [{r['status'].upper():9s}] {r['asset_kind']:5s} {r['episode_slug']}/{r['asset_file']} | {when} | YT: {vid}")


def cmd_auth(_args):
    if not CLIENT_SECRETS.exists():
        raise FileNotFoundError(
            f"Missing {CLIENT_SECRETS}. Download your Google Cloud OAuth Desktop client JSON "
            f"for the @DeltaProof Manager account and save it there."
        )
    from google_auth_oauthlib.flow import InstalledAppFlow

    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS), YT_SCOPES)
    creds = flow.run_local_server(port=0)
    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    print(f"Saved YouTube OAuth token to {TOKEN_FILE}")


def get_youtube_service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    if not TOKEN_FILE.exists():
        raise FileNotFoundError(f"Missing {TOKEN_FILE}. Run: python scheduler/youtube_scheduler.py auth")
    creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), YT_SCOPES)
    if not creds.valid and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def cmd_publish(args):
    conn = connect_db()
    rows = conn.execute(
        "SELECT * FROM releases WHERE status = 'planned' ORDER BY scheduled_utc, id"
    ).fetchall()
    if not rows:
        print("No planned releases ready to publish.")
        return

    if not args.live:
        print("=== DRY-RUN PREVIEW (Pass --live to actually upload to YouTube) ===")
        for r in rows:
            print(f"  WOULD UPLOAD #{r['id']}: {r['title']} ({r['asset_kind']}) @ {r['scheduled_utc']} | r2={r['r2_key']} | thumb={r['thumbnail_key'] or '-'}")
        return

    from googleapiclient.http import MediaFileUpload

    yt = get_youtube_service()
    s3, bucket, _ = get_r2_client()
    DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)

    for r in rows:
        local_mp4 = DOWNLOADS_DIR / f"{r['episode_slug']}-{r['asset_file']}"
        print(f"Downloading {r['r2_key']} -> {local_mp4.name} ...")
        s3.download_file(bucket, r["r2_key"], str(local_mp4))

        body = {
            "snippet": {
                "title": r["title"][:100],
                "description": r["description"],
                "tags": json.loads(r["tags_json"]),
                "categoryId": "27",
                "defaultLanguage": "en-US",
                "defaultAudioLanguage": "en-US",
            },
            "status": {
                "privacyStatus": "private",
                "publishAt": r["scheduled_utc"],
                "selfDeclaredMadeForKids": False,
            },
        }
        try:
            media = MediaFileUpload(str(local_mp4), mimetype="video/mp4", resumable=True)
            req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
            resp = req.execute()
            vid_id = resp["id"]
            print(f"[UPLOADED] {r['asset_file']} -> https://youtu.be/{vid_id} (scheduled {r['scheduled_utc']})")

            if r["thumbnail_key"]:
                local_thumb = DOWNLOADS_DIR / f"{r['episode_slug']}-thumbnail.png"
                s3.download_file(bucket, r["thumbnail_key"], str(local_thumb))
                yt.thumbnails().set(
                    videoId=vid_id,
                    media_body=MediaFileUpload(str(local_thumb), mimetype="image/png"),
                ).execute()
                print(f"[THUMBNAIL SET] {vid_id}")

            if r["captions_key"]:
                local_srt = DOWNLOADS_DIR / f"{r['episode_slug']}-captions.srt"
                s3.download_file(bucket, r["captions_key"], str(local_srt))
                yt.captions().insert(
                    part="snippet",
                    body={
                        "snippet": {
                            "videoId": vid_id,
                            "language": "en-US",
                            "name": "English (US)",
                            "isDraft": False,
                        }
                    },
                    media_body=MediaFileUpload(str(local_srt), mimetype="application/x-subrip"),
                ).execute()
                print(f"[CAPTIONS UPLOADED] {vid_id}")

            conn.execute(
                "UPDATE releases SET status = 'scheduled', youtube_video_id = ?, last_error = NULL, updated_at = ? WHERE id = ?",
                (vid_id, dt.datetime.now(dt.timezone.utc).isoformat(), r["id"]),
            )
            conn.commit()
        except Exception as exc:
            conn.execute(
                "UPDATE releases SET status = 'failed', last_error = ?, updated_at = ? WHERE id = ?",
                (str(exc), dt.datetime.now(dt.timezone.utc).isoformat(), r["id"]),
            )
            conn.commit()
            print(f"[FAILED] #{r['id']}: {exc}")


def main():
    parser = argparse.ArgumentParser(description="DeltaProof YouTube-only Direct API Scheduler")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sync-r2", help="Import new episode manifests from Cloudflare R2")
    sub.add_parser("plan", help="Auto-assign US-audience Tue/Fri 2:00 PM EST release slots")
    sub.add_parser("status", help="Show local scheduler queue and YouTube IDs")
    sub.add_parser("auth", help="Run one-time YouTube Data API v3 OAuth login")
    p_pub = sub.add_parser("publish", help="Preview or execute scheduled YouTube uploads")
    p_pub.add_argument("--live", action="store_true", help="Actually upload via YouTube Data API v3")
    args = parser.parse_args()

    {"sync-r2": cmd_sync_r2, "plan": cmd_plan, "status": cmd_status, "auth": cmd_auth, "publish": cmd_publish}[args.cmd](args)


if __name__ == "__main__":
    main()
