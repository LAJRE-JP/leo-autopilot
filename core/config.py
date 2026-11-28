"""Load rules.yaml and .env. Every segment reads limits from here."""
from pathlib import Path
import os
import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def rules() -> dict:
    with open(ROOT / "config" / "rules.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def secret(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing {name} in .env")
    return value
