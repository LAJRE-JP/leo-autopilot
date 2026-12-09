"""Browser sessions for ielove, itandi and REINS.

Each site keeps its own persistent profile in data/i-listings/browser/<site>/ so logins
(including ielove's 2-step session) are reused between runs. Never committed.
"""
from __future__ import annotations
from contextlib import contextmanager

from playwright.sync_api import sync_playwright, BrowserContext

from . import DATA

PROFILES = DATA / "browser"


@contextmanager
def session(site: str, headless: bool = True):
    """Yield a persistent BrowserContext for one site."""
    profile = PROFILES / site
    profile.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        ctx: BrowserContext = p.chromium.launch_persistent_context(
            str(profile), headless=headless, locale="ja-JP",
            viewport={"width": 1366, "height": 900})
        ctx.set_default_timeout(30_000)
        try:
            yield ctx
        finally:
            ctx.close()
