"""Approval gate and kill switch shared by all segments."""
import json
from datetime import datetime
from .config import rules, ROOT

KILL_FILE = ROOT / "logs" / "killed.json"


def autonomy(segment: str) -> int:
    return int(rules().get(segment, {}).get("autonomy", 1))


def may_execute(segment: str) -> bool:
    """True only when the segment is fully automatic and not killed."""
    return autonomy(segment) >= 3 and not is_killed(segment)


def kill(segment: str, reason: str) -> None:
    state = json.loads(KILL_FILE.read_text()) if KILL_FILE.exists() else {}
    state[segment] = {"reason": reason, "at": datetime.now().isoformat()}
    KILL_FILE.write_text(json.dumps(state, indent=2))
    # TODO: send alert via core notification channel


def is_killed(segment: str) -> bool:
    if not KILL_FILE.exists():
        return False
    return segment in json.loads(KILL_FILE.read_text())
