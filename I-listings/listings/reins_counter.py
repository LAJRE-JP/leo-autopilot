"""Monthly REINS access counter. Every page load must call hit() first.

Cap: listings.reins_monthly_access_cap in config/rules.yaml. At the cap the run stops and alerts.
"""
from __future__ import annotations
import json
from datetime import date

from core.config import rules
from . import DATA

COUNTER = DATA / "reins_access.json"


class CapReached(RuntimeError):
    pass


def _month() -> str:
    return date.today().strftime("%Y-%m")


def used() -> int:
    if not COUNTER.exists():
        return 0
    return int(json.loads(COUNTER.read_text(encoding="utf-8")).get(_month(), 0))


def cap() -> int:
    return int(rules()["listings"]["reins_monthly_access_cap"])


def hit(n: int = 1) -> int:
    """Count n accesses. Raises CapReached before going over the cap."""
    current = used()
    if current + n > cap():
        raise CapReached(f"REINS monthly access cap {cap()} reached ({current} used in {_month()})")
    state = json.loads(COUNTER.read_text(encoding="utf-8")) if COUNTER.exists() else {}
    state[_month()] = current + n
    COUNTER.write_text(json.dumps(state, indent=2), encoding="utf-8")
    return current + n
