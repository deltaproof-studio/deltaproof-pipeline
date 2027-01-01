"""One shared project reservation per Pacific day, no automatic retries."""

import hashlib
import json
import os
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import boto3
from botocore.exceptions import ClientError


def storage():
    client = boto3.client(
        "s3",
        region_name="auto",
        endpoint_url=f"https://{os.environ['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
    )
    return client, os.environ["R2_BUCKET_NAME"]


def capacity(client, bucket, extra):
    used = sum(
        item["Size"]
        for page in client.get_paginator("list_objects_v2").paginate(Bucket=bucket)
        for item in page.get("Contents", [])
    )
    if used + extra > 7_000_000_000:
        raise RuntimeError(
            "Shared bucket safety ceiling reached. Stop without deleting anything."
        )


def fingerprint(parts, model, voice, version):
    data = [model, voice, version, [(p.text, p.speech_metadata.style) for p in parts]]
    return hashlib.sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()


def restore(wav, digest, slug):
    client, bucket = storage()
    key = f"deltaproof/narration/{digest}.wav"
    marker = wav.with_suffix(".sha256")
    if (
        wav.exists()
        and marker.exists()
        and marker.read_text() == digest
        and wav.stat().st_size > 4096
    ):
        return True
    if (
        wav.exists()
        and not marker.exists()
        and os.getenv("LEGACY_CACHE") == "true"
        and slug == "002-kelly-criterion-why-all-in-breaks"
    ):
        # Never promote old audio under an edited voice or style.
        if digest != "cf8a940eeb6863020d8de67e88e4c69e6abacef2d07806b7b24e1e2868ed3c90":
            raise ValueError("Unexpected legacy synthesis settings")
        capacity(client, bucket, wav.stat().st_size)
        client.upload_file(str(wav), bucket, key)
        marker.write_text(digest)
        print("Migrated launch narration from GitHub cache. Zero TTS calls.")
        return True
    try:
        obj = client.get_object(Bucket=bucket, Key=key)
    except ClientError as e:
        if e.response["Error"]["Code"] not in ("NoSuchKey", "404"):
            raise
        return False
    tmp = wav.with_suffix(".partial")
    tmp.write_bytes(obj["Body"].read())
    if tmp.stat().st_size != obj["ContentLength"] or tmp.stat().st_size <= 4096:
        raise ValueError("Incomplete narration")
    install(tmp, wav, digest)
    print("Restored durable narration. Zero TTS calls.")
    return True


def install(tmp, wav, digest):
    for name in ("timing.json", "captions.json", "captions.srt", "narration.sha256"):
        (wav.parent / name).unlink(missing_ok=True)
    tmp.replace(wav)
    wav.with_suffix(".sha256").write_text(digest)


def reserve(digest):
    if os.getenv("ALLOW_FREE_TTS") != "true":
        raise RuntimeError("Cache miss in cache-only mode. No TTS requested.")
    client, bucket = storage()
    capacity(client, bucket, 600_000_000)
    now = datetime.now(UTC)
    day = now.astimezone(ZoneInfo("America/Los_Angeles")).date()
    # Conditional writes also protect against concurrent jobs and ambiguous timeouts.
    for key in (f"day-{day}", f"minute-{int(now.timestamp()) // 60}"):
        client.put_object(
            Bucket=bucket,
            Key=f"deltaproof/quota/{key}",
            Body=digest.encode(),
            IfNoneMatch="*",
        )
    return client, bucket
