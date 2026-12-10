"""One normalized listing, whatever the source (ielove BB, itandi BB, REINS)."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Station:
    line: str
    station: str
    walk_min: Optional[int] = None


@dataclass
class Listing:
    source: str                         # ielove_bb | itandi_bb | reins
    source_id: str
    url: str = ""
    building_name: str = ""
    room_no: str = ""
    property_type: str = ""             # マンション / アパート / 一戸建 ...
    address: str = ""                   # 東京都千代田区神田多町2丁目1-3
    stations: list[Station] = field(default_factory=list)
    layout: str = ""                    # 1R / 1K / 1LDK ...
    area_m2: Optional[float] = None
    floor: Optional[int] = None
    building_floors: Optional[int] = None
    built_ym: str = ""                  # yyyy/mm
    structure: str = ""                 # 木造 / 鉄骨造 / RC / SRC ...
    rent: Optional[int] = None          # yen
    mgmt_fee: Optional[int] = None      # yen (管理費 + 共益費)
    deposit: str = ""                   # as shown, e.g. "0円" / "1ヶ月"
    key_money: str = ""
    transaction_type: str = ""         # 一般媒介 / 専任 / 貸主 ...
    ad_permission: str = "unknown"      # yes | no | pending | unknown (explicit flag at the source)
    broker_terms: str = ""              # text addressed to brokers: 仲介業者様へ, 広告料, 手数料 split, 客付けメッセージ
    ad_evidence: str = ""               # why the listing may be advertised (keyword match or consent record)
    consent_by: str = ""                # role of the broker who gave consent: 元付 / 仲介 / 代理
    review_tags: list[str] = field(default_factory=list)   # soft search criteria not met or unknown
    foreigner_ok: Optional[bool] = None
    available: Optional[bool] = None    # None = not checked
    equipment: list[str] = field(default_factory=list)
    remarks: str = ""
    motozuke_name: str = ""
    motozuke_tel: str = ""
    checked_at: str = ""                # ISO timestamp of last check at the source

    def key(self) -> str:
        """Cross-source identity: same building + room = same unit."""
        name = self.building_name.replace(" ", "").replace("　", "")
        return f"{name}|{self.room_no}"

    def to_dict(self) -> dict:
        return asdict(self)
