"""Alerts shared by all segments.

Every alert is printed and appended to logs/alerts.log (one JSON object per line).
Sending to a phone (NOTIFY_CHANNEL in .env) is not built yet.
"""
import json
import os
from datetime import datetime
from .config import ROOT

ALERT_LOG = ROOT / "logs" / "alerts.log"


def alert(segment: str, kind: str, message: str) -> None:
    entry = {"at": datetime.now().isoformat(timespec="seconds"),
             "segment": segment, "kind": kind, "message": message}
    ALERT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(ALERT_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"ALERT [{segment}] {kind}: {message}")
    if os.getenv("NOTIFY_CHANNEL"):
        print("  (NOTIFY_CHANNEL is set but sending is not built yet — logged only)")
