"""Private state for the daily Actions job and the local production reader."""

import base64
import datetime as dt
import gzip
import json
import os
import re
import subprocess
import sys

import feedback
from analytics_auth import SCOPES, connect
from botocore.exceptions import ClientError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from youtube_scheduler import SECRETS_DIR, get_r2_client, verified_channel

REPO = "deltaproof-studio/deltaproof-pipeline"
KEY = SECRETS_DIR / "feedback.key"
OBJECT = "deltaproof/private/feedback-v1.bin"
MAX_SIZE = 8 * 1024 * 1024


def provision():
    """Local only. Send no upload grant, database or metrics to GitHub."""
    creds = connect()
    if set(creds.scopes or []) != set(SCOPES):
        raise ValueError("Expected only read-only scopes")
    if not KEY.exists():
        with KEY.open("xb") as out:
            out.write(AESGCM.generate_key(bit_length=256))
    payload = {
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "refresh_token": creds.refresh_token,
        "channel": (SECRETS_DIR / "channel.id").read_text().strip(),
        "key": base64.b64encode(KEY.read_bytes()).decode(),
    }
    subprocess.run(
        [
            "gh",
            "secret",
            "set",
            "FEEDBACK_ACCESS",
            "--repo",
            REPO,
            "--env",
            "analytics",
        ],
        input=json.dumps(payload).encode(),
        check=True,
    )


def cloud_login():
    payload = json.loads(os.environ.pop("FEEDBACK_ACCESS"))
    creds = Credentials(
        None,
        refresh_token=payload["refresh_token"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=payload["client_id"],
        client_secret=payload["client_secret"],
        scopes=SCOPES,
    )
    creds.refresh(Request())
    if set(creds.granted_scopes or SCOPES) != set(SCOPES):
        raise ValueError("Unexpected scopes")
    if (
        verified_channel(build("youtube", "v3", credentials=creds))
        != payload["channel"]
    ):
        raise ValueError("Unexpected channel")
    return creds, base64.b64decode(payload["key"])


def seal(data, key):
    nonce = os.urandom(12)
    raw = gzip.compress(json.dumps(data).encode())
    if len(raw) > MAX_SIZE - 28:
        raise ValueError("State exceeds limit")
    return nonce + AESGCM(key).encrypt(nonce, raw, OBJECT.encode())


def unseal(blob, key):
    raw = AESGCM(key).decrypt(blob[:12], blob[12:], OBJECT.encode())
    return json.loads(gzip.decompress(raw))


def restore(store, bucket, key, initial=False):
    try:
        response = store.get_object(Bucket=bucket, Key=OBJECT)
    except ClientError as err:
        if initial and err.response["Error"]["Code"] == "NoSuchKey":
            return None
        raise
    data = unseal(response["Body"].read(MAX_SIZE + 1), key)
    for name, content in data.items():
        if not re.fullmatch(r"(?:history|reach)/\d{4}-\d\d-\d\d\.json", name):
            raise ValueError("Bad archive path")
        feedback.save(feedback.ROOT / name, content)
    newest = max(name for name in data if name.startswith("history/"))
    local = feedback.ROOT / "latest.json"
    if (
        not local.exists()
        or json.loads(local.read_text())["end"] <= data[newest]["end"]
    ):
        feedback.save(local, data[newest])
    return response["ETag"]


def collect():
    if (
        os.getenv("GITHUB_REPOSITORY") != REPO
        or os.getenv("GITHUB_REF") != "refs/heads/main"
    ):
        raise ValueError("Unexpected repository or branch")
    creds, key = cloud_login()
    store, bucket, _ = get_r2_client()
    etag = restore(store, bucket, key, initial=True)
    result = feedback.run(creds)
    latest = json.loads((feedback.ROOT / "latest.json").read_text())
    data = {}
    for folder in ("history", "reach"):
        for path in (feedback.ROOT / folder).glob("*.json"):
            if latest["start"] <= path.stem <= latest["end"]:
                data[folder + "/" + path.name] = json.loads(path.read_text())
    condition = {"IfMatch": etag} if etag else {"IfNoneMatch": "*"}
    store.put_object(
        Bucket=bucket,
        Key=OBJECT,
        Body=seal(data, key),
        ContentType="application/octet-stream",
        CacheControl="private, no-store",
        **condition,
    )
    return result


def pull():
    store, bucket, _ = get_r2_client()
    restore(store, bucket, KEY.read_bytes())
    latest = json.loads((feedback.ROOT / "latest.json").read_text())
    age = dt.datetime.now(feedback.PACIFIC).date() - dt.date.fromisoformat(
        latest["end"]
    )
    if age.days > 1 or latest["errors"]:
        raise RuntimeError("Stale or incomplete report")


if __name__ == "__main__":
    try:
        result = {"provision": provision, "collect": collect, "pull": pull}[
            sys.argv[1]
        ]()
    except Exception as exc:  # noqa: BLE001 - no sensitive errors in logs
        print("Feedback operation failed:", type(exc).__name__)
        result = 1
    sys.exit(result or 0)
