"""Separate, offline, read-only YouTube authorization for DeltaProof."""

import json
import sys

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from youtube_scheduler import CLIENT_SECRETS, SECRETS_DIR, verified_channel

TOKEN = SECRETS_DIR / "analytics_token.json"
SCOPES = [
    "https://www.googleapis.com/auth/" + s
    for s in ("youtube.readonly", "yt-analytics.readonly")
]


def connect(login=False):
    client = json.loads(CLIENT_SECRETS.read_text(encoding="utf-8-sig"))["installed"]
    if login:
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS), SCOPES)
        creds = flow.run_local_server(
            host="127.0.0.1",
            port=0,
            prompt="consent",
            access_type="offline",
            authorization_prompt_message="Choose @DeltaProof and approve read-only access.",
            success_message="Return to Codex for channel verification. You can close this tab.",
            timeout_seconds=1200,
        )
    else:
        creds = Credentials.from_authorized_user_file(str(TOKEN))
    if creds.client_id != client["client_id"] or not creds.refresh_token:
        raise ValueError("Reconnect the analytics client")
    if not creds.valid:
        creds.refresh(Request())
    if not set(SCOPES).issubset(creds.granted_scopes or creds.scopes or []):
        raise ValueError("Missing consent")
    yt = build("youtube", "v3", credentials=creds)
    if verified_channel(yt) != (SECRETS_DIR / "channel.id").read_text().strip():
        raise ValueError("Wrong channel")
    tmp = TOKEN.with_suffix(".tmp")
    tmp.write_text(creds.to_json())
    tmp.replace(TOKEN)
    if login:
        from datetime import date

        (SECRETS_DIR / "analytics.consent").write_text(date.today().isoformat())
    return creds


if __name__ == "__main__":
    try:
        connect(True)
        print("Verified @DeltaProof analytics identity")
    except Exception as exc:  # noqa: BLE001 - redact Google errors and isolate report failures
        sys.exit("Connection failed: " + type(exc).__name__)
