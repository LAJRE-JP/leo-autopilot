"""Alerts shared by all segments.

Every alert is printed and appended to logs/alerts.log (one JSON object per line).
NOTIFY_CHANNEL=email sends each alert by SMTP (settings in .env or GitHub Secrets).
An alert with the same segment, kind and message as one already logged today is not emailed again.
"""
import json
import os
import smtplib
from datetime import datetime
from email.message import EmailMessage
from .config import ROOT

ALERT_LOG = ROOT / "logs" / "alerts.log"


def _logged_today(segment: str, kind: str, message: str) -> bool:
    if not ALERT_LOG.exists():
        return False
    today = datetime.now().date().isoformat()
    for line in ALERT_LOG.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if (e.get("at", "").startswith(today)
                and (e.get("segment"), e.get("kind"), e.get("message")) == (segment, kind, message)):
            return True
    return False


def _send_email(subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = os.environ["NOTIFY_EMAIL_FROM"]
    msg["To"] = os.environ["NOTIFY_EMAIL_TO"]
    msg.set_content(body)
    host = os.getenv("SMTP_HOST") or "smtp.gmail.com"
    port = int(os.getenv("SMTP_PORT") or 587)
    with smtplib.SMTP(host, port, timeout=30) as s:
        s.starttls()
        s.login(os.environ["NOTIFY_EMAIL_FROM"], os.environ["NOTIFY_TOKEN"])
        s.send_message(msg)


def alert(segment: str, kind: str, message: str) -> None:
    repeat = _logged_today(segment, kind, message)
    entry = {"at": datetime.now().isoformat(timespec="seconds"),
             "segment": segment, "kind": kind, "message": message}
    ALERT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(ALERT_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"ALERT [{segment}] {kind}: {message}")

    channel = os.getenv("NOTIFY_CHANNEL", "").strip().lower()
    if not channel:
        return
    if channel != "email":
        print(f"  (NOTIFY_CHANNEL={channel} is not built — logged only)")
        return
    if repeat:
        print("  (same alert already logged today — email skipped)")
        return
    try:
        _send_email(f"[leo-autopilot] {segment} {kind}",
                    f"{message}\n\nat {entry['at']}\nsegment {segment}\nkind {kind}\n")
        print("  (emailed)")
    except Exception as e:  # never stop a job because email failed
        print(f"  (email failed: {type(e).__name__}: {e})")
