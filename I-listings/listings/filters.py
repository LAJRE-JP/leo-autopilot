"""Check a listing against listings.search and the ad-permission rules in config/rules.yaml."""
from __future__ import annotations
import re
import unicodedata
from datetime import date

from .model import Listing

WARDS_23 = ["千代田区", "中央区", "港区", "新宿区", "文京区", "台東区", "墨田区", "江東区",
            "品川区", "目黒区", "大田区", "世田谷区", "渋谷区", "中野区", "杉並区", "豊島区",
            "北区", "荒川区", "板橋区", "練馬区", "足立区", "葛飾区", "江戸川区"]


def _in_area(address: str, areas: list[str]) -> bool:
    for a in areas:
        if a == "東京都23区":
            rest = address.removeprefix("東京都")
            if address.startswith("東京都") and any(rest.startswith(w) for w in WARDS_23):
                return True
        elif a and a in address:
            return True
    return False


def _age_years(built_ym: str, today: date) -> float | None:
    try:
        y, m = (int(x) for x in built_ym.replace("-", "/").split("/")[:2])
    except ValueError:
        return None
    return (today.year - y) + (today.month - m) / 12


def _keyword_hit(text: str, keyword: str) -> bool:
    text = unicodedata.normalize("NFKC", text)
    keyword = unicodedata.normalize("NFKC", keyword)
    if keyword.isascii() and keyword.isalpha():
        # "AD" as its own word only (not inside ADDRESS etc.)
        return re.search(rf"(?<![A-Za-z]){re.escape(keyword)}(?![A-Za-z])", text, re.I) is not None
    return keyword in text


def ad_permission(listing: Listing, lrules: dict) -> str:
    """Return the evidence that the listing may be advertised, or "" if there is none.

    Order: explicit 広告可 flag at the source, keyword in the broker terms,
    recorded consent from a broker in listings.consent_from.
    """
    if listing.ad_permission == "yes":
        return "source flag: 広告可"
    if listing.ad_permission == "no":
        return ""
    for kw in lrules.get("ad_permission_keywords") or []:
        if _keyword_hit(listing.broker_terms, kw):
            return f"keyword: {kw}"
    if listing.consent_by and listing.consent_by in (lrules.get("consent_from") or []):
        return f"consent: {listing.consent_by}"
    return ""


def check(listing: Listing, lrules: dict, today: date | None = None) -> list[str]:
    """Return the reasons the listing fails listings rules. Empty list = it may be published.

    Always hard: ad permission, availability, and criteria in listings.search_hard (area).
    Other search criteria fail only when listings.search_strict is true; otherwise they are
    written to listing.review_tags for Leo's review. Sets listing.ad_evidence.
    """
    today = today or date.today()
    search = lrules.get("search") or {}
    fails: list[str] = []
    misses: list[tuple[str, str]] = []      # (criterion key in listings.search, message)

    areas = search.get("areas") or []
    if areas and not _in_area(listing.address, areas):
        misses.append(("areas", f"area: {listing.address or 'unknown'}"))

    if listing.rent is None:
        misses.append(("rent_max", "rent: unknown"))
    else:
        if search.get("rent_min") is not None and listing.rent < search["rent_min"]:
            misses.append(("rent_min", f"rent {listing.rent} < {search['rent_min']}"))
        if search.get("rent_max") is not None and listing.rent > search["rent_max"]:
            misses.append(("rent_max", f"rent {listing.rent} > {search['rent_max']}"))

    layouts = search.get("layouts") or []
    if layouts and listing.layout not in layouts:
        misses.append(("layouts", f"layout: {listing.layout or 'unknown'}"))

    max_walk = search.get("max_walk_min")
    if max_walk is not None:
        walks = [s.walk_min for s in listing.stations if s.walk_min is not None]
        if not walks:
            misses.append(("max_walk_min", "walk: unknown"))
        elif min(walks) > max_walk:
            misses.append(("max_walk_min", f"walk {min(walks)} min > {max_walk}"))

    max_age = search.get("max_building_age")
    if max_age is not None:
        age = _age_years(listing.built_ym, today)
        if age is None:
            misses.append(("max_building_age", "building age: unknown"))
        elif age > max_age:
            misses.append(("max_building_age", f"building age {age:.0f} > {max_age}"))

    if search.get("foreigner_ok") and listing.foreigner_ok is not True:
        misses.append(("foreigner_ok", "外国籍可: " + ("no" if listing.foreigner_ok is False else "unknown")))

    # Hard criteria reject; the rest become review tags unless search_strict is true.
    strict = bool(lrules.get("search_strict", True))
    hard = set(lrules.get("search_hard") or [])
    listing.review_tags = []
    for key, msg in misses:
        (fails if strict or key in hard else listing.review_tags).append(msg)

    if lrules.get("require_ad_permission") or lrules.get("require_consent"):
        listing.ad_evidence = ad_permission(listing, lrules)
        if not listing.ad_evidence:
            fails.append("広告可: no flag, keyword or consent")

    if listing.available is False:
        fails.append("not available")

    return fails
