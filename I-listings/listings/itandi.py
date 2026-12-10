"""itandi BB: parse a rental detail page (https://itandibb.com/rent_rooms/<id>) into a Listing.

The page text is label / value lines (mapped 2026-12-10 from a live page). Parsing works on
page.inner_text("body"), so it does not depend on CSS class names.
"""
from __future__ import annotations
import re
from datetime import datetime

from .model import Listing, Station

BASE = "https://itandibb.com"
EMPTY = {"", "入力なし", "なし", "-"}
# 広告掲載可否 on itandi -> Listing.ad_permission
AD_MAP = {"可": "yes", "可能": "yes", "不可": "no", "要連絡": "pending"}


def _yen(text: str) -> int | None:
    """'15万円' -> 150000, '8,000円' -> 8000, '入力なし' -> None."""
    text = text.replace(",", "").strip()
    m = re.search(r"([\d.]+)万円", text)
    if m:
        return int(round(float(m.group(1)) * 10000))
    m = re.search(r"(\d+)円", text)
    return int(m.group(1)) if m else None


def _part(text: str, label: str) -> str:
    """'賃料: 15万円/管理費: 入力なし/共益費: 8,000円' , '共益費' -> '8,000円'."""
    m = re.search(rf"{label}:\s*([^/]+)", text)
    return m.group(1).strip() if m else ""


class _Lines:
    def __init__(self, text: str):
        self.lines = [ln.strip() for ln in text.splitlines()]

    def after(self, label: str, start: int = 0) -> str:
        """First non-empty line after the first line equal to label."""
        for i in range(start, len(self.lines)):
            if self.lines[i] == label:
                for nxt in self.lines[i + 1:]:
                    if nxt:
                        return nxt
        return ""

    def index(self, label: str) -> int:
        try:
            return self.lines.index(label)
        except ValueError:
            return -1

    def block(self, start_label: str, end_label: str) -> list[str]:
        i, j = self.index(start_label), self.index(end_label)
        if i < 0:
            return []
        j = j if j > i else len(self.lines)
        return [ln for ln in self.lines[i + 1:j] if ln]


def parse_detail(text: str, room_id: str) -> Listing:
    L = _Lines(text)
    lst = Listing(source="itandi_bb", source_id=room_id, url=f"{BASE}/rent_rooms/{room_id}")

    # Title line sits just above the price line "15万円（+共 8,000円）"
    for i, ln in enumerate(L.lines):
        if re.match(r"^[\d.]+万円（", ln) and i > 0:
            title = next((t for t in reversed(L.lines[:i]) if t), "")
            name, _, room = title.rpartition(" ")
            lst.building_name, lst.room_no = (name, room) if name else (title, "")
            break

    fee_line = L.after("賃料")
    lst.rent = _yen(_part(fee_line, "賃料"))
    fees = [_yen(_part(fee_line, k)) for k in ("管理費", "共益費")]
    lst.mgmt_fee = sum(f for f in fees if f) if any(fees) else 0

    dep_line = L.after("敷礼保")
    lst.deposit, lst.key_money = _part(dep_line, "敷金"), _part(dep_line, "礼金")

    addr = L.block("所在地", "広告費")
    lst.address = next((a for a in addr if a.startswith(("東京都", "神奈川県", "埼玉県", "千葉県"))
                        or re.match(r"^\S+[都道府県]", a)), "")
    for a in addr:
        m = re.match(r"^(.+?)\s+(\S+?)駅\s*徒歩(\d+)分", a)
        if m:
            lst.stations.append(Station(m.group(1), m.group(2), int(m.group(3))))

    lst.layout = L.after("間取り")
    m = re.search(r"([\d.]+)", L.after("専有面積"))
    lst.area_m2 = float(m.group(1)) if m else None
    m = re.search(r"(\d+)階", L.after("所在階"))
    lst.floor = int(m.group(1)) if m else None
    m = re.search(r"地上(\d+)階", L.after("階建"))
    lst.building_floors = int(m.group(1)) if m else None
    m = re.search(r"(\d{4})年(\d{1,2})月", L.after("築年数"))
    lst.built_ym = f"{m.group(1)}/{int(m.group(2)):02d}" if m else ""
    lst.structure = L.after("構造")
    lst.property_type = L.after("建物種別")
    lst.transaction_type = L.after("取引態様")

    ad = L.after("広告掲載可否")
    lst.ad_permission = AD_MAP.get(ad, "unknown")
    ad_fee = L.after("広告費")
    # itandi's 広告費 column is the AD; label it so the AD keyword rule can see it.
    terms = [f"広告費(AD): {ad_fee}"] if ad_fee not in EMPTY else []
    terms += [f"取引態様: {lst.transaction_type}", f"広告掲載可否: {ad or '入力なし'}"]
    lst.broker_terms = " / ".join(terms)

    equip = L.block("設備・詳細", "費用その他")
    lst.equipment = [e.strip() for ln in equip for e in ln.split(" / ")
                     if e.strip() and e not in ("建物設備", "主な設備", "通信設備", "セキュリティ", "収納", "バス・トイレ")]
    if "外国籍可" in text:
        lst.foreigner_ok = True

    # The general 備考 is the last 備考 heading, before 周辺施設
    idx = [i for i, ln in enumerate(L.lines) if ln == "備考"]
    end = L.index("周辺施設")
    if idx:
        lst.remarks = "\n".join(ln for ln in L.lines[idx[-1] + 1:(end if end > idx[-1] else None)] if ln)

    lst.motozuke_name = L.after("お問い合わせ先")
    tel = re.search(r"^0\d{9,10}$", L.after(lst.motozuke_name) if lst.motozuke_name else "")
    lst.motozuke_tel = tel.group(0) if tel else ""

    status = next((s for s in ("募集中", "申込あり", "申込中", "募集停止", "成約") if s in L.lines), "")
    lst.available = True if status == "募集中" else (False if status else None)
    lst.checked_at = datetime.now().isoformat(timespec="seconds")
    return lst
