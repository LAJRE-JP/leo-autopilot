"""Check a listing against listings.search and the ad-permission rules in config/rules.yaml."""
from __future__ import annotations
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


def check(listing: Listing, search: dict, require_ad_permission: bool,
          today: date | None = None) -> list[str]:
    """Return the reasons the listing fails. Empty list = it matches.

    Unknown values fail with a reason, so nothing is published on missing data.
    """
    today = today or date.today()
    fails: list[str] = []

    areas = search.get("areas") or []
    if areas and not _in_area(listing.address, areas):
        fails.append(f"area: {listing.address or 'unknown'}")

    if listing.rent is None:
        fails.append("rent: unknown")
    else:
        if search.get("rent_min") is not None and listing.rent < search["rent_min"]:
            fails.append(f"rent {listing.rent} < {search['rent_min']}")
        if search.get("rent_max") is not None and listing.rent > search["rent_max"]:
            fails.append(f"rent {listing.rent} > {search['rent_max']}")

    layouts = search.get("layouts") or []
    if layouts and listing.layout not in layouts:
        fails.append(f"layout: {listing.layout or 'unknown'}")

    max_walk = search.get("max_walk_min")
    if max_walk is not None:
        walks = [s.walk_min for s in listing.stations if s.walk_min is not None]
        if not walks:
            fails.append("walk: unknown")
        elif min(walks) > max_walk:
            fails.append(f"walk {min(walks)} min > {max_walk}")

    max_age = search.get("max_building_age")
    if max_age is not None:
        age = _age_years(listing.built_ym, today)
        if age is None:
            fails.append("building age: unknown")
        elif age > max_age:
            fails.append(f"building age {age:.0f} > {max_age}")

    if search.get("foreigner_ok") and listing.foreigner_ok is not True:
        fails.append("外国籍可: " + ("no" if listing.foreigner_ok is False else "unknown"))

    if require_ad_permission and listing.ad_permission != "yes":
        fails.append(f"広告可: {listing.ad_permission}")

    if listing.available is False:
        fails.append("not available")

    return fails
