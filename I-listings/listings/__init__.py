"""Segment I listing pipeline. Run scripts from the repo root, e.g. python I-listings/explore.py itandi"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEGMENT = ROOT / "I-listings"
# Runtime data (BB/REINS listing data, browser sessions, Gmail token). data/* is git-ignored.
DATA = ROOT / "data" / "i-listings"
DATA.mkdir(parents=True, exist_ok=True)
