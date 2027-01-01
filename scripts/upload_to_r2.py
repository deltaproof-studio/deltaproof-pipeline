"""Uploads rendered DeltaProof MP4s, thumbnails, captions, and scheduler manifest.json to Cloudflare R2."""

import argparse
import hashlib
import json
import mimetypes
import os
from pathlib import Path

import boto3
import budget
from dotenv import load_dotenv


def main():
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Path to episodes/<slug>")
    args = parser.parse_args()

    ep_dir = Path(args.episode)
    sb = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
    slug = sb["episode_slug"]

    account_id = os.environ["R2_ACCOUNT_ID"]
    bucket = os.environ["R2_BUCKET_NAME"]
    prefix = os.getenv("R2_PREFIX", "deltaproof/episodes").strip("/")
    public_base = os.getenv("R2_PUBLIC_BASE_URL", "").rstrip("/")

    s3 = boto3.client(
        "s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
    )

    uploaded = []
    thumbnail_entry = None
    files_to_push = [
        ep_dir / "renders" / name
        for name in ["master-16x9.mp4"] + [i["id"] + ".mp4" for i in sb["shorts"]]
    ]
    for name in ("thumbnail.png", "thumbnail-short.png"):
        p = ep_dir / "renders" / name
        if p.exists():
            files_to_push.append(p)
    srt = ep_dir / "tmp" / "captions.srt"
    if srt.exists():
        files_to_push.append(srt)

    if not srt.exists() or not (ep_dir / "renders" / "thumbnail.png").exists():
        raise ValueError("Missing captions or thumbnail")
    budget.capacity(s3, bucket, sum(f.stat().st_size for f in files_to_push) + 100000)
    for fp in files_to_push:
        if fp.name.startswith("raw-"):
            continue
        key = f"{prefix}/{slug}/{fp.name}"
        ctype = mimetypes.guess_type(fp.name)[0] or "application/octet-stream"
        s3.upload_file(str(fp), bucket, key, ExtraArgs={"ContentType": ctype})
        url = f"{public_base}/{key}" if public_base else f"r2://{bucket}/{key}"
        entry = {"file": fp.name, "key": key, "url": url}
        with fp.open("rb") as f:
            entry["sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
        uploaded.append(entry)
        if fp.name == "thumbnail.png":
            thumbnail_entry = entry
        print(f"Uploaded -> {url}")

    manifest = {
        "revision": os.getenv("GITHUB_SHA"),
        "shorts": sb["shorts"],
        "channel": "DeltaProof",
        "episode_slug": slug,
        "metadata": sb["metadata"],
        "thumbnail": thumbnail_entry,
        "assets": uploaded,
    }
    manifest_path = ep_dir / "renders" / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    m_key = f"{prefix}/{slug}/manifest.json"
    s3.upload_file(
        str(manifest_path), bucket, m_key, ExtraArgs={"ContentType": "application/json"}
    )
    print(f"Published scheduler manifest -> {m_key}")


if __name__ == "__main__":
    main()
