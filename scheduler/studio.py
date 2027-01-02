"""Single writer. R2 carries authenticated, encrypted queue checkpoints between runners."""

import base64
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import cloud_feedback as cf
import youtube_scheduler as y
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

OBJECT = "deltaproof/private/studio-v1.bin"
KEY = y.SECRETS_DIR / "publisher.key"
ROOT = Path("episodes")
ACTIVE = Path("current.txt")


def secret(name, content):
    subprocess.run(
        ["gh", "secret", "set", name, "--repo", cf.REPO, "--env", "publisher"],
        input=content.encode(),
        check=True,
    )


def provision():
    creds = Credentials.from_authorized_user_file(str(y.TOKEN_FILE))
    creds.refresh(Request())
    if set(creds.granted_scopes or creds.scopes) != set(y.YT_SCOPES):
        raise ValueError("Unexpected upload scopes")
    channel = y.verified_channel(build("youtube", "v3", credentials=creds))
    store, bucket, _ = y.get_r2_client()
    exists = any(
        o["Key"] == OBJECT
        for o in store.list_objects_v2(Bucket=bucket, Prefix=OBJECT).get("Contents", [])
    )
    if not exists:
        if KEY.exists():
            raise ValueError("Missing production checkpoint")
        KEY.write_bytes(AESGCM.generate_key(bit_length=256))
        released = [
            dict(r)
            for r in y.connect_db().execute(
                "SELECT episode_slug,asset_kind,scheduled_utc,youtube_video_id FROM releases WHERE youtube_video_id IS NOT NULL"
            )
        ]
        initial = {"history": released, "next": 0, "active": None}
        store.put_object(
            Bucket=bucket,
            Key=OBJECT,
            Body=encrypt(initial, KEY.read_bytes()),
            IfNoneMatch="*",
        )
    else:
        decrypt(
            store.get_object(Bucket=bucket, Key=OBJECT)["Body"].read(), KEY.read_bytes()
        )
    secret(
        "UPLOAD_ACCESS",
        json.dumps(
            {
                "client_id": creds.client_id,
                "client_secret": creds.client_secret,
                "refresh_token": creds.refresh_token,
                "channel": channel,
            }
        ),
    )
    secret("STUDIO_KEY", base64.b64encode(KEY.read_bytes()).decode())
    secret("REPORT_KEY", base64.b64encode(cf.KEY.read_bytes()).decode())


def encrypt(data, key):
    n = os.urandom(12)
    return n + AESGCM(key).encrypt(n, json.dumps(data).encode(), OBJECT.encode())


def decrypt(blob, key):
    return json.loads(AESGCM(key).decrypt(blob[:12], blob[12:], OBJECT.encode()))


def youtube():
    grant = json.loads(os.environ.pop("UPLOAD_ACCESS"))
    creds = Credentials(
        None,
        refresh_token=grant["refresh_token"],
        client_id=grant["client_id"],
        client_secret=grant["client_secret"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=y.YT_SCOPES,
    )
    creds.refresh(Request())
    api = build("youtube", "v3", credentials=creds)
    if y.verified_channel(api) != grant["channel"]:
        raise ValueError("Wrong channel")
    return api


def slot(history, clock):
    cutoff = clock + dt.timedelta(hours=6)
    day = cutoff.astimezone(y.ET).date()
    taken = {
        dt.datetime.fromisoformat(r["scheduled_utc"]).astimezone(y.ET).date()
        for r in history
        if r["scheduled_utc"]
    }
    for n in range(15):
        d = day + dt.timedelta(days=n)
        t = dt.datetime.combine(d, dt.time(14), y.ET)
        if (
            t > cutoff
            and d.weekday() in (1, 4)
            and not any(d + dt.timedelta(days=i) in taken for i in range(3))
        ):
            return t
    raise ValueError("Schedule full")


class Queue:
    def __init__(self):
        self.store, self.bucket, _ = y.get_r2_client()
        self.key = base64.b64decode(os.environ.pop("STUDIO_KEY"))
        obj = self.store.get_object(Bucket=self.bucket, Key=OBJECT)
        self.etag = obj["ETag"]
        self.data = decrypt(obj["Body"].read(), self.key)

    def save(self):
        result = self.store.put_object(
            Bucket=self.bucket,
            Key=OBJECT,
            Body=encrypt(self.data, self.key),
            IfMatch=self.etag,
        )
        self.etag = result["ETag"]

    def prepare(self):
        import budget
        import editor

        active = self.data["active"]
        target = slot(self.data["history"], y.now())
        preview = os.getenv("DRAFT_ONLY") == "true"
        due = dt.datetime.fromisoformat(active["target"]) if active else target
        if not preview and due - y.now() > dt.timedelta(hours=88):
            return
        budget.capacity(self.store, self.bucket, 600_000_000)
        if not active:
            direction = "Build a testable question with a surprising payoff."
            try:
                cf.restore(
                    self.store, self.bucket, base64.b64decode(os.environ["REPORT_KEY"])
                )
                report = json.loads((cf.feedback.ROOT / "latest.json").read_text())
                if (
                    dt.datetime.now(cf.feedback.PACIFIC).date()
                    - dt.date.fromisoformat(report["end"])
                ).days <= 2:
                    for kind, label in [("long", "Documentary"), ("short", "Shorts")]:
                        item = next(
                            (v for v in report["videos"] if v["kind"] == kind), None
                        )
                        if item:
                            # Only translate experiment categories to editorial directions.
                            for start, text in [
                                ("Start", "Lead with the surprising result."),
                                (
                                    "Test a concrete",
                                    "Frame the title as a concrete experiment.",
                                ),
                                ("Shorten", "Use shorter explanations."),
                                ("Test a specific", "Open with an American example."),
                            ]:
                                if item["next_test"].startswith(start):
                                    direction += " " + label + ": " + text
            except (ValueError, KeyError, FileNotFoundError):
                pass
            import trends

            used = self.data.setdefault("used_pairs", [])
            for _ in range(5):
                number, trend_match = trends.pick_pair(
                    self.data["next"], len(editor.PAIRS), used_pairs=used
                )
                try:
                    facts = editor.evidence(number)
                except (IndexError, ValueError, TypeError, StopIteration):
                    used.append(number)
                    if number == self.data["next"]:
                        self.data["next"] += 1
                    continue
                pair_direction = direction
                if trend_match:
                    pair_direction += (
                        f" Current US trending topic context: {trend_match[:80]}."
                    )
                board = editor.make(number, facts, pair_direction, self)
                if any(
                    r.get("title") == board["metadata"]["title"]
                    for r in self.data["history"]
                ):
                    used.append(number)
                    if number == self.data["next"]:
                        self.data["next"] += 1
                    continue
                used.append(number)
                while self.data["next"] in used:
                    self.data["next"] += 1
                active = self.data["active"] = {
                    "board": board,
                    "target": y.iso(target),
                    "progress": {},
                    "direction": pair_direction,
                    "trend_match": trend_match,
                }
                self.save()
                break
        if not active:
            self.save()
            raise ValueError("Missing evidence")
        if preview:
            return
        board = active["board"]
        ep = ROOT / board["episode_slug"]
        ep.mkdir(parents=True, exist_ok=True)
        (ep / "storyboard.json").write_text(json.dumps(board))
        ACTIVE.write_text(str(ep))
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            print("ready=true", file=out)

    def publish(self, api):
        active = self.data["active"]
        board = active["board"]
        slug = board["episode_slug"]
        ep = ROOT / slug
        if json.loads((ep / "storyboard.json").read_text()) != board:
            raise ValueError("Wrong package")
        rev = hashlib.sha256(json.dumps(board).encode()).hexdigest()[:40]
        path = y.DOWNLOADS_DIR / slug / rev
        path.mkdir(parents=True, exist_ok=True)
        assets = []
        for name in [
            "master-16x9.mp4",
            "short-01.mp4",
            "short-02.mp4",
            "thumbnail.png",
            "captions.srt",
        ]:
            local = path / name
            (ep / "renders" / name).replace(local)
            with local.open("rb") as stream:
                assets.append(
                    {
                        "file": name,
                        "key": f"runner/{slug}/{name}",
                        "sha256": hashlib.file_digest(stream, "sha256").hexdigest(),
                    }
                )
        c = y.connect_db()
        with c:
            y.ingest(
                c,
                {
                    "channel": "DeltaProof",
                    "episode_slug": slug,
                    "metadata": board["metadata"],
                    "shorts": board["shorts"],
                    "revision": rev,
                    "assets": assets,
                },
                "runner",
            )
        rows = y.check_package(c, slug, None, None)
        if len(rows) != 3:
            raise ValueError("Incomplete episode")
        progress = active["progress"]
        target = dt.datetime.fromisoformat(active["target"]).astimezone(y.ET)
        if not progress and target <= y.now() + dt.timedelta(hours=4):
            target = slot(self.data["history"], y.now())
            active["target"] = y.iso(target)
        for i, row in enumerate(rows):
            name = row["asset_file"]
            prev = progress.get(name, {})
            if prev.get("status") == "scheduled":
                continue
            if prev.get("status") == "uploading":
                raise ValueError("Ambiguous upload. Prevent retry.")
            when = target + dt.timedelta(days=i)
            if when <= y.now() + dt.timedelta(hours=2):
                when = slot(
                    self.data["history"] + list(progress.values()), y.now()
                ) + dt.timedelta(days=i)
            digest = hashlib.sha256((rev + row["hashes"]).encode()).hexdigest()
            with c:
                c.execute(
                    "UPDATE releases SET approved=?, scheduled_utc=?, status=?,youtube_video_id=? WHERE id=?",
                    (
                        digest,
                        y.iso(when),
                        prev.get("status", "planned"),
                        prev.get("youtube_video_id"),
                        row["id"],
                    ),
                )

            def read(rid=row["id"]):
                return c.execute("SELECT * FROM releases WHERE id=?", (rid,)).fetchone()

            def checkpoint(read=read, name=name):
                r = read()
                progress[name] = {
                    k: r[k]
                    for k in (
                        "title",
                        "episode_slug",
                        "asset_kind",
                        "scheduled_utc",
                        "status",
                        "youtube_video_id",
                    )
                }
                self.save()

            if prev.get("youtube_video_id"):
                status = (
                    api.videos()
                    .list(part="status", id=prev["youtube_video_id"])
                    .execute()["items"][0]["status"]
                )
                if status.get("publishAt") or status["privacyStatus"] == "public":
                    prev["status"] = "scheduled"
                    self.save()
                    continue
            y.upload_one(c, read(), api, None, None, checkpoint)
            checkpoint()
        if len(progress) != 3 or any(
            r["status"] != "scheduled" for r in progress.values()
        ):
            raise ValueError("Unconfirmed release")
        c.close()
        self.data["history"].extend(progress.values())
        self.data["active"] = None
        self.data["next"] += 1
        self.save()


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "provision":
        provision()
    elif (
        os.environ.get("GITHUB_REPOSITORY") == cf.REPO
        and os.environ.get("GITHUB_REF") == "refs/heads/main"
    ):
        if cmd == "verify":
            youtube()
            Queue()
        elif cmd == "prepare":
            Queue().prepare()
        elif cmd == "publish":
            Queue().publish(youtube())
        else:
            raise ValueError("Unknown phase")
    else:
        sys.exit(1)
