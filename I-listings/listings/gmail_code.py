"""Read ielove's 2-step login code from Gmail (read-only, one sender only).

One-time setup (Leo):
  1. Google Cloud console: enable the Gmail API, create an OAuth client of type "Desktop app",
     download it as data/i-listings/gmail_client.json.
  2. Run:  python I-listings/listings/gmail_code.py --setup   (browser opens once to approve read-only access)
The token is saved to data/i-listings/gmail_token.json. Both files stay on this PC (data/ is git-ignored).
"""
from __future__ import annotations
import base64
import re
import sys
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1])]
    __package__ = "listings"

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from core.config import secret
from listings import DATA

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
CLIENT = DATA / "gmail_client.json"
TOKEN = DATA / "gmail_token.json"
# Code length is unconfirmed; accept 4–8 digits standing alone.
CODE_RE = re.compile(r"(?<!\d)(\d{4,8})(?!\d)")


def _creds(interactive: bool = False) -> Credentials:
    creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES) if TOKEN.exists() else None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        if not interactive:
            raise RuntimeError("Gmail access not set up: run gmail_code.py --setup")
        creds = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES).run_local_server(port=0)
    TOKEN.write_text(creds.to_json(), encoding="utf-8")
    return creds


def _body_text(payload: dict) -> str:
    parts = [payload] + payload.get("parts", [])
    out = []
    for p in parts:
        data = p.get("body", {}).get("data")
        if data and p.get("mimeType", "").startswith("text/"):
            out.append(base64.urlsafe_b64decode(data).decode("utf-8", "replace"))
        if p is not payload and p.get("parts"):
            out.append(_body_text(p))
    return "\n".join(out)


def wait_for_code(after_epoch: float, timeout_s: int = 300, poll_s: int = 10) -> str:
    """Return the code from the newest ielove email received after after_epoch."""
    sender = secret("IELOVE_2FA_SENDER")
    svc = build("gmail", "v1", credentials=_creds(), cache_discovery=False)
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        q = f"from:{sender} newer_than:1d"
        msgs = svc.users().messages().list(userId="me", q=q, maxResults=5).execute().get("messages", [])
        for m in msgs:
            msg = svc.users().messages().get(userId="me", id=m["id"], format="full").execute()
            if int(msg["internalDate"]) / 1000 < after_epoch:
                continue
            match = CODE_RE.search(_body_text(msg["payload"]))
            if match:
                return match.group(1)
        time.sleep(poll_s)
    raise TimeoutError(f"No ielove code email from {sender} within {timeout_s}s")


if __name__ == "__main__":
    if "--setup" in sys.argv:
        _creds(interactive=True)
        print(f"Gmail read-only access saved to {TOKEN}")
