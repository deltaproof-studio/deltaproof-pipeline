import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

import boto3
from dotenv import load_dotenv

SCHEDULER_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCHEDULER_DIR.parent
DB_PATH = SCHEDULER_DIR / "deltaproof_scheduler.db"
SECRETS_DIR = SCHEDULER_DIR / "secrets"
CLIENT_SECRETS = SECRETS_DIR / "client_secrets.json"
PENDING = SECRETS_DIR / "pending.json"
RETRY = SECRETS_DIR / "verify_after.txt"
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
    cols = {i[1] for i in conn.execute("PRAGMA table_info(releases)")}
    for field in ("revision", "hashes", "approved", "stats"):
        if field not in cols:
            conn.execute(f"ALTER TABLE releases ADD COLUMN {field} TEXT")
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


ET = ZoneInfo("America/New_York")
UTC = dt.UTC


def now():
    return dt.datetime.now(UTC)


def iso(t):
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate(title, desc):
    if (
        not title.strip()
        or not desc.strip()
        or len(title) > 100
        or len(desc.encode()) > 5000
        or re.search(
            r"YOUR_HANDLE|INSERT_|TODO|\[LINK\]|PLACEHOLDER|[<>]|\{\{",
            title + " " + desc,
            re.IGNORECASE,
        )
    ):
        raise ValueError("Invalid or unfinished metadata")


def ingest(c, m, prefix):
    slug = m["episode_slug"]
    if m["channel"] != "DeltaProof" or not re.fullmatch(r"\d{3,}-[a-z0-9-]+", slug):
        raise ValueError("Unexpected destination")
    revision = m.get("revision", "")
    if not re.fullmatch("[a-f0-9]{40}", revision):
        print("Holding legacy manifest", slug)
        return
    board = json.loads(
        (REPO_ROOT / "episodes" / slug / "storyboard.json").read_text(encoding="utf8")
    )
    if board["metadata"] != m["metadata"] or board["shorts"] != m["shorts"]:
        raise ValueError("Rendered metadata differs from local storyboard")
    assets = {a["file"]: a for a in m["assets"]}
    short = {s["id"] + ".mp4": s for s in m["shorts"]}
    if not 2 <= len(short) <= 3 or any(
        not re.fullmatch(r"short-0[123]\.mp4", f) for f in short
    ):
        raise ValueError("Invalid short package")
    files = ["master-16x9.mp4", *sorted(short)]
    for f in [*files, "thumbnail.png", "captions.srt"]:
        a = assets[f]
        if a["key"] != f"{prefix}/{slug}/{f}" or not re.fullmatch(
            "[a-f0-9]{64}", a["sha256"]
        ):
            raise ValueError("Unexpected asset path or digest")
    hashes = {f: assets[f]["sha256"] for f in [*files, "thumbnail.png", "captions.srt"]}
    if len(set(hashes.values())) != len(hashes):
        raise ValueError("Duplicate media")
    titles = set()
    for f in files:
        spec = short.get(f, m["metadata"])
        title, desc = spec["title"], spec["description"]
        validate(title, desc)
        if title.casefold() in titles:
            raise ValueError("Duplicate title")
        titles.add(title.casefold())
        c.execute(
            """INSERT INTO releases
          (episode_slug,asset_file,asset_kind,r2_key,thumbnail_key,captions_key,title,description,tags_json,
           status,created_at,updated_at,revision,hashes)
          VALUES(?,?,?,?,?,?,?,?,?,'queued',?,?,?,?)
          ON CONFLICT(episode_slug,asset_file) DO UPDATE SET
           title=excluded.title,description=excluded.description,tags_json=excluded.tags_json,
           r2_key=excluded.r2_key,thumbnail_key=excluded.thumbnail_key,captions_key=excluded.captions_key,
           updated_at=excluded.updated_at,revision=excluded.revision,hashes=excluded.hashes
          WHERE releases.status IN ('planned','queued') AND releases.youtube_video_id IS NULL""",
            (
                slug,
                f,
                "short" if f in short else "long",
                assets[f]["key"],
                None if f in short else assets["thumbnail.png"]["key"],
                None if f in short else assets["captions.srt"]["key"],
                title,
                desc,
                json.dumps(m["metadata"]["tags"]),
                iso(now()),
                iso(now()),
                revision,
                json.dumps(hashes, sort_keys=True),
            ),
        )
    for row in c.execute(
        "SELECT id,asset_file FROM releases WHERE episode_slug=? AND status IN ('planned','queued')",
        (slug,),
    ):
        if row["asset_file"] not in files:
            c.execute("UPDATE releases SET status='retired' WHERE id=?", (row["id"],))


def cmd_sync_r2(_args):
    s, b, p = get_r2_client()
    c = connect_db()
    with c:
        for page in s.get_paginator("list_objects_v2").paginate(
            Bucket=b, Prefix=p + "/"
        ):
            for obj in page.get("Contents", []):
                if obj["Key"].endswith("/manifest.json"):
                    m = json.loads(
                        s.get_object(Bucket=b, Key=obj["Key"])["Body"].read()
                    )
                    if obj["Key"] != f"{p}/{m['episode_slug']}/manifest.json":
                        raise ValueError("Unexpected manifest location")
                    ingest(c, m, p)


def plan(c, clock):
    cutoff = clock + dt.timedelta(hours=4)
    c.execute(
        """UPDATE releases SET status='queued', scheduled_utc=NULL
                 WHERE status='planned' AND scheduled_utc<=? AND youtube_video_id IS NULL""",
        (iso(cutoff),),
    )
    # A delayed parent must stay ahead of its pending Shorts.
    c.execute("""UPDATE releases SET status='queued', scheduled_utc=NULL
        WHERE status='planned' AND asset_kind='short' AND youtube_video_id IS NULL AND episode_slug IN
        (SELECT episode_slug FROM releases WHERE status='queued' AND asset_kind='long')""")
    existing = c.execute(
        "SELECT * FROM releases WHERE scheduled_utc IS NOT NULL AND status!='retired'"
    ).fetchall()
    taken = {r["scheduled_utc"] for r in existing}
    parents = {
        r["episode_slug"]: dt.datetime.fromisoformat(r["scheduled_utc"]).astimezone(ET)
        for r in existing
        if r["asset_kind"] == "long"
    }
    for r in c.execute(
        "SELECT * FROM releases WHERE status='queued' ORDER BY episode_slug,asset_file"
    ).fetchall():
        slug = r["episode_slug"]
        long = r["asset_kind"] == "long"
        if not long and slug not in parents:
            continue
        day = cutoff.astimezone(ET).date()
        if not long:
            day = max(day, parents[slug].date() + dt.timedelta(days=1))
        while True:
            slot = dt.datetime.combine(day, dt.time(14), ET)
            if (
                slot > cutoff
                and (slot.weekday() in (1, 4)) == long
                and iso(slot) not in taken
            ):
                break
            day += dt.timedelta(days=1)
        taken.add(iso(slot))
        if long:
            parents[slug] = slot
        c.execute(
            "UPDATE releases SET scheduled_utc=?,status='planned',updated_at=? WHERE id=?",
            (iso(slot), iso(clock), r["id"]),
        )


def cmd_plan(_args):
    with connect_db() as c:
        plan(c, now())


def verified_channel(yt):
    items = yt.channels().list(part="snippet", mine=True).execute()["items"]
    if (
        len(items) != 1
        or items[0]["snippet"].get("customUrl", "").lower() != "@deltaproof"
    ):
        raise RuntimeError("OAuth must select @DeltaProof only")
    cid = items[0]["id"]
    pin = SECRETS_DIR / "channel.id"
    if pin.exists() and pin.read_text().strip() != cid:
        raise RuntimeError("Channel ID changed")
    return cid


def fetch(row, key, s, bucket):
    f = Path(key).name
    expected = json.loads(row["hashes"])[f]
    folder = DOWNLOADS_DIR / row["episode_slug"] / row["revision"]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f

    def valid():
        if not path.exists():
            return False
        with path.open("rb") as handle:
            return hashlib.file_digest(handle, "sha256").hexdigest() == expected

    if not valid():
        s.download_file(bucket, key, str(path))
        if not valid():
            raise ValueError("Media changed after review")
    return path


def inspect_media(path, short):
    probe = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
        )
    )
    video, audio = [
        next(x for x in probe["streams"] if x["codec_type"] == kind)
        for kind in ("video", "audio")
    ]
    duration = float(video["duration"])
    if (
        (video["width"], video["height"]) != ((1080, 1920) if short else (1920, 1080))
        or abs(duration - float(audio["duration"])) > 0.65
        or duration < 30
        or (short and duration > 56)
    ):
        raise ValueError("Invalid dimensions, length or A/V duration mismatch")
    report = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "info",
            "-xerror",
            "-i",
            str(path),
            "-af",
            "volumedetect",
            "-vf",
            "fps=1,scale=320:-2,blackdetect=d=2:pix_th=0.04:pic_th=0.99",
            "-f",
            "null",
            "-",
        ],
        stderr=subprocess.PIPE,
        check=True,
    ).stderr.decode(errors="replace")
    level = re.search(r"mean_volume: ([-\d.]+)", report)
    if not level or float(level[1]) < -38 or "black_start:" in report:
        raise ValueError("Blank video or quiet soundtrack")
    print(path.name, round(duration, 2), "seconds", level[1], "dB")


def check_package(c, slug, s, b):
    rows = c.execute(
        "SELECT * FROM releases WHERE episode_slug=? AND status!='retired' ORDER BY asset_file",
        (slug,),
    ).fetchall()
    if not rows or not rows[0]["revision"] or len({r["hashes"] for r in rows}) != 1:
        raise ValueError("Incomplete or mixed revisions")
    r = rows[0]
    if {item["asset_file"] for item in rows} != {
        f for f in json.loads(r["hashes"]) if f.endswith(".mp4")
    }:
        raise ValueError("Missing release")
    for item in rows:
        validate(item["title"], item["description"])
        path = fetch(item, item["r2_key"], s, b)
        inspect_media(path, item["asset_kind"] == "short")
    thumb = fetch(r, r["thumbnail_key"], s, b)
    from PIL import Image

    with Image.open(thumb) as image:
        if image.size != (1280, 720) or thumb.stat().st_size > 2_000_000:
            raise ValueError("Invalid thumbnail")
        image.verify()
    if "-->" not in fetch(r, r["captions_key"], s, b).read_text(encoding="utf8"):
        raise ValueError("Missing subtitles")
    return rows


def cmd_review(args):
    c = connect_db()
    s, b, _ = get_r2_client()
    rows = check_package(c, args.slug, s, b)
    r = rows[0]
    print("Verify the content in", DOWNLOADS_DIR / args.slug / r["revision"])
    digest = hashlib.sha256((r["revision"] + r["hashes"]).encode()).hexdigest()
    print("Package", digest)
    if args.accept:
        if args.accept != digest:
            raise ValueError("Package changed")
        with c:
            c.execute(
                "UPDATE releases SET approved=? WHERE episode_slug=? AND hashes=?",
                (digest, args.slug, r["hashes"]),
            )


def approved(r):
    return bool(
        r["revision"]
        and r["approved"]
        == hashlib.sha256((r["revision"] + r["hashes"]).encode()).hexdigest()
    )


def cmd_status(_args):
    conn = connect_db()
    rows = conn.execute("SELECT * FROM releases ORDER BY id").fetchall()
    if not rows:
        print(
            "Scheduler DB is empty. Run: python scheduler/youtube_scheduler.py sync-r2"
        )
        return
    brief = SCHEDULER_DIR / "feedback" / "latest.json"
    if brief.exists():
        try:
            data = json.loads(brief.read_text())
            print("Local feedback through", data["end"])
            for kind in ("long", "short"):
                videos = [v for v in data["videos"] if v["kind"] == kind]
                if videos:
                    selected = next((v for v in videos if not v["next_test"].startswith("Keep")), videos[0])
                    print(kind, selected["id"], selected["next_test"])
        except (ValueError, OSError, KeyError, TypeError):
            print("Feedback unavailable")
    print(f"=== DeltaProof YouTube Scheduler ({DB_PATH.name}) ===")
    for r in rows:
        vid = r["youtube_video_id"] or "-"
        when = r["scheduled_utc"] or "unscheduled"
        print(
            f"  #{r['id']:02d} [{r['status'].upper():9s}] {r['asset_kind']:5s} {r['episode_slug']}/{r['asset_file']} | {when} | YT: {vid}"
        )


def cmd_auth(_args):
    if not CLIENT_SECRETS.exists():
        raise FileNotFoundError(
            f"Missing {CLIENT_SECRETS}. Download your Google Cloud OAuth Desktop client JSON "
            f"for the @DeltaProof Manager account and save it there."
        )
    from google_auth_oauthlib.flow import InstalledAppFlow

    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS), YT_SCOPES)
    creds = flow.run_local_server(
        port=0,
        prompt="consent",
        authorization_prompt_message="Select @DeltaProof in your browser.",
    )
    if not creds.refresh_token:
        raise RuntimeError("Offline consent required")
    previous = PENDING if PENDING.exists() else TOKEN_FILE
    if (
        previous.exists()
        and json.loads(previous.read_text())["client_id"] != creds.client_id
    ):
        # A replacement desktop client must authenticate independently.
        RETRY.unlink(missing_ok=True)
    PENDING.write_text(creds.to_json(), encoding="utf-8")
    verify_pending()


def defer_quota():
    pacific = ZoneInfo("America/Los_Angeles")
    day = now().astimezone(pacific).date() + dt.timedelta(days=1)
    RETRY.write_text(iso(dt.datetime.combine(day, dt.time(0, 10), pacific)))
    print("YouTube quota exhausted. Next eligible UTC check:", RETRY.read_text())


def verify_pending():
    if RETRY.exists() and RETRY.read_text() > iso(now()):
        print("Waiting for YouTube quota reset", RETRY.read_text())
        return False
    if not PENDING.exists():
        return True
    from googleapiclient.errors import HttpError

    try:
        cid = verified_channel(get_youtube_service(PENDING))
    except HttpError as exc:
        if b"quotaExceeded" in exc.content:
            defer_quota()
            return False
        raise RuntimeError("Channel lookup failed. Uploads disabled.") from None
    (SECRETS_DIR / "channel.id").write_text(cid)
    PENDING.replace(TOKEN_FILE)
    (SECRETS_DIR / "upload.consent").write_text(dt.date.today().isoformat())
    print("Verified and pinned @DeltaProof")
    return True


def get_youtube_service(path=TOKEN_FILE):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    if not path.exists():
        raise FileNotFoundError(
            f"Missing {TOKEN_FILE}. Run: python scheduler/youtube_scheduler.py auth"
        )
    client = json.loads(CLIENT_SECRETS.read_text(encoding="utf-8-sig"))["installed"]
    if json.loads(path.read_text())["client_id"] != client["client_id"]:
        raise RuntimeError("Desktop client changed. Run auth for the replacement.")
    creds = Credentials.from_authorized_user_file(str(path), YT_SCOPES)
    if not creds.valid and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        path.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def upload_one(c, r, yt, s, b, checkpoint=None):
    from googleapiclient.http import MediaFileUpload

    validate(r["title"], r["description"])
    if not approved(r):
        raise RuntimeError("Unreviewed media")
    vid = r["youtube_video_id"]
    if r["scheduled_utc"] <= iso(now() + dt.timedelta(hours=1)):
        raise RuntimeError("Replan this slot before upload")
    if not vid:
        path = fetch(r, r["r2_key"], s, b)
        body = {
            "snippet": {
                "title": r["title"],
                "description": r["description"],
                "tags": json.loads(r["tags_json"]),
                "categoryId": "27",
                "defaultLanguage": "en-US",
                "defaultAudioLanguage": "en-US",
            },
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False},
        }
        with c:
            locked = c.execute(
                """UPDATE releases SET status='uploading' WHERE id=? AND status='planned'
                     AND approved=? AND hashes=? AND youtube_video_id IS NULL""",
                (r["id"], r["approved"], r["hashes"]),
            )
            if not locked.rowcount:
                return
        if checkpoint:
            checkpoint()
        # An ambiguous response stays 'uploading' for manual reconciliation.
        vid = (
            yt.videos()
            .insert(
                part="snippet,status",
                body=body,
                media_body=MediaFileUpload(
                    str(path), mimetype="video/mp4", resumable=True
                ),
            )
            .execute()["id"]
        )
        with c:
            c.execute(
                "UPDATE releases SET status='finishing', youtube_video_id=? WHERE id=?",
                (vid, r["id"]),
            )
        if checkpoint:
            checkpoint()
    if r["thumbnail_key"]:
        path = fetch(r, r["thumbnail_key"], s, b)
        yt.thumbnails().set(
            videoId=vid, media_body=MediaFileUpload(str(path), mimetype="image/png")
        ).execute()
    if r["captions_key"]:
        tracks = yt.captions().list(part="snippet", videoId=vid).execute()["items"]
        if not any(i["snippet"]["name"] == "English (US)" for i in tracks):
            path = fetch(r, r["captions_key"], s, b)
            yt.captions().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": vid,
                        "language": "en-US",
                        "name": "English (US)",
                        "isDraft": False,
                    }
                },
                media_body=MediaFileUpload(str(path), mimetype="application/x-subrip"),
            ).execute()
    if r["scheduled_utc"] <= iso(now() + dt.timedelta(hours=1)):
        raise RuntimeError("Private upload needs a future slot")
    result = (
        yt.videos()
        .update(
            part="status",
            body={
                "id": vid,
                "status": {
                    "privacyStatus": "private",
                    "selfDeclaredMadeForKids": False,
                    "publishAt": r["scheduled_utc"],
                },
            },
        )
        .execute()
    )
    if (
        not result["status"].get("publishAt")
        or iso(dt.datetime.fromisoformat(result["status"]["publishAt"]))
        != r["scheduled_utc"]
    ):
        raise RuntimeError("YouTube did not confirm scheduling")
    with c:
        c.execute(
            "UPDATE releases SET status='scheduled',last_error=NULL,updated_at=? WHERE id=?",
            (iso(now()), r["id"]),
        )


def reconcile(c, yt):
    rows = c.execute(
        """SELECT * FROM releases WHERE youtube_video_id IS NOT NULL AND
       (status!='published' OR scheduled_utc>?)""",
        (iso(now() - dt.timedelta(days=30)),),
    ).fetchall()
    results = {}
    for pos in range(0, len(rows), 50):
        ids = ",".join(r["youtube_video_id"] for r in rows[pos : pos + 50])
        batch = yt.videos().list(part="status,statistics", id=ids).execute()["items"]
        results.update({item["id"]: item for item in batch})
    for row in rows:
        remote = results.get(row["youtube_video_id"])
        if not remote:
            raise RuntimeError("Remote video missing, review before continuing")
        status = remote["status"]
        if status["privacyStatus"] == "public":
            state = "published"
        elif status.get("publishAt"):
            state = "scheduled"
        elif row["status"] == "finishing":
            continue
        else:
            state = "held"
        with c:
            c.execute(
                "UPDATE releases SET status=?,stats=?,updated_at=? WHERE id=?",
                (
                    state,
                    json.dumps(remote.get("statistics", {})),
                    iso(now()),
                    row["id"],
                ),
            )


def cmd_publish(args):
    c = connect_db()
    if args.live:
        if not verify_pending():
            return
        yt = get_youtube_service()
        try:
            verified_channel(yt)
        except Exception as e:  # noqa: BLE001 - redact remote API errors
            if b"quotaExceeded" in getattr(e, "content", b""):
                defer_quota()
                return
            raise RuntimeError("Channel check failed. No uploads.") from None
        if not (SECRETS_DIR / "channel.id").exists():
            raise RuntimeError("Complete DeltaProof authentication first")
        try:
            reconcile(c, yt)
        except Exception as exc:  # noqa: BLE001 - preserve state without logging request details
            if b"quotaExceeded" in getattr(exc, "content", b""):
                defer_quota()
                return
            raise RuntimeError("Remote reconciliation failed. No uploads.") from None
        s, b, _ = get_r2_client()
    rows = c.execute(
        "SELECT * FROM releases WHERE status IN ('planned','finishing') ORDER BY scheduled_utc,id"
    ).fetchall()
    for r in rows:
        print("READY" if approved(r) else "HOLD", r["scheduled_utc"], r["title"])
        if not args.live or not approved(r):
            continue
        if (
            r["asset_kind"] == "short"
            and not c.execute(
                """SELECT 1 FROM releases WHERE episode_slug=?
          AND asset_kind='long' AND status IN ('scheduled','published')""",
                (r["episode_slug"],),
            ).fetchone()
        ):
            continue
        try:
            upload_one(c, r, yt, s, b)
        except Exception as exc:  # noqa: BLE001 - preserve state without logging request details
            if b"quotaExceeded" in getattr(exc, "content", b""):
                defer_quota()
                with c:
                    c.execute(
                        "UPDATE releases SET status='planned' WHERE id=? AND status='uploading' AND youtube_video_id IS NULL",
                        (r["id"],),
                    )
            with c:
                c.execute(
                    "UPDATE releases SET last_error=? WHERE id=?",
                    (type(exc).__name__, r["id"]),
                )
            raise RuntimeError(
                f"Release {r['id']} stopped: {type(exc).__name__}. Check status before retry."
            ) from None


def cmd_cycle(args):
    cmd_sync_r2(args)
    cmd_plan(args)
    args.live = (
        verify_pending()
        and TOKEN_FILE.exists()
        and (SECRETS_DIR / "channel.id").exists()
    )
    if not args.live:
        print("YouTube connection pending. Preview only.")
    cmd_publish(args)
    cmd_status(args)


def main():
    parser = argparse.ArgumentParser()
    cmds = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("sync-r2", "plan", "auth", "status", "cycle"):
        cmds.add_parser(cmd)
    review = cmds.add_parser("review")
    review.add_argument("slug")
    review.add_argument("--accept")
    publish = cmds.add_parser("publish")
    publish.add_argument("--live", action="store_true")
    args = parser.parse_args()
    globals()["cmd_" + args.cmd.replace("-", "_")](args)


if __name__ == "__main__":
    main()
