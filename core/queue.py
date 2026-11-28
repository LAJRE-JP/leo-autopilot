"""Request queue between segments and the control tower.

  python -m core.queue post <segment> <type> "<title>"   create a request in <segment>/outbox
  python -m core.queue collect                           rebuild H-control/INBOX.md from all outboxes
  python -m core.queue route                             send answers in H-control/DECISIONS.md to segment inboxes
"""
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTROL = ROOT / "H-control"
TYPES = {"question", "review", "approval", "feedback", "alert"}
PRIORITY_ORDER = {"urgent": 0, "normal": 1, "low": 2}


def segments():
    return sorted(p for p in ROOT.iterdir() if p.is_dir() and re.match(r"^[A-Z]-", p.name))


def read_meta(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    meta = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.split("#")[0].strip()
        body = m.group(2)
    else:
        body = text
    req = re.search(r"## Request\n(.*?)(\n## |\Z)", body, re.S)
    meta["summary"] = req.group(1).strip().splitlines()[0] if req and req.group(1).strip() else ""
    meta["path"] = path
    return meta


def post(segment: str, rtype: str, title: str) -> Path:
    if rtype not in TYPES:
        sys.exit(f"type must be one of {sorted(TYPES)}")
    seg = ROOT / segment
    if not seg.is_dir():
        sys.exit(f"unknown segment folder: {segment}")
    letter = segment[0]
    existing = [int(m.group(1)) for p in (seg / "outbox").glob(f"{letter}-*.md")
                if (m := re.match(rf"{letter}-(\d+)", p.stem))]
    rid = f"{letter}-{(max(existing) + 1 if existing else 1):03d}"
    priority = "urgent" if rtype == "alert" else "normal"
    path = seg / "outbox" / f"{rid}.md"
    path.write_text(
        f"---\nid: {rid}\nsegment: {segment}\ntype: {rtype}\npriority: {priority}\n"
        f"status: open\ncreated: {date.today()}\n---\n## Request\n{title}\n\n"
        "## Context\n\n## Options\n1. \n2. \n\n## Recommendation\n\n## Answer\n",
        encoding="utf-8")
    print(path)
    return path


def collect() -> Path:
    open_reqs = []
    for seg in segments():
        for p in sorted((seg / "outbox").glob("*.md")):
            meta = read_meta(p)
            if meta.get("status", "open") == "open":
                open_reqs.append(meta)
    open_reqs.sort(key=lambda m: (PRIORITY_ORDER.get(m.get("priority"), 1), m.get("created", "")))
    lines = [f"# INBOX — {date.today()}", "",
             f"{len(open_reqs)} open request(s). Answer in DECISIONS.md as `ID: answer`.", "",
             "| ID | Segment | Type | Priority | Since | Request |",
             "| --- | --- | --- | --- | --- | --- |"]
    for m in open_reqs:
        rel = m["path"].relative_to(ROOT)
        lines.append(f"| [{m.get('id')}](../{rel}) | {m.get('segment')} | {m.get('type')} | "
                     f"{m.get('priority')} | {m.get('created')} | {m['summary']} |")
    out = CONTROL / "INBOX.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(open_reqs)} open -> {out}")
    return out


def route() -> int:
    """Lines in DECISIONS.md like `B-001: approve` are copied to the request and the segment inbox."""
    decisions = CONTROL / "DECISIONS.md"
    routed = 0
    for line in decisions.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*-?\s*([A-Z]-\d{3})\s*:\s*(.+)$", line)
        if not m:
            continue
        rid, answer = m.group(1), m.group(2).strip()
        seg = next((s for s in segments() if s.name.startswith(rid[0] + "-")), None)
        if not seg:
            continue
        req = seg / "outbox" / f"{rid}.md"
        if not req.exists() or read_meta(req).get("status") != "open":
            continue
        text = req.read_text(encoding="utf-8").replace("status: open", "status: answered", 1)
        text = text.rstrip() + f"\n{answer} ({date.today()})\n"
        req.write_text(text, encoding="utf-8")
        (seg / "inbox" / f"{rid}.md").write_text(text, encoding="utf-8")
        routed += 1
    print(f"routed {routed} answer(s)")
    return routed


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "post" and len(sys.argv) == 5:
        post(sys.argv[2], sys.argv[3], sys.argv[4])
    elif cmd == "collect":
        collect()
    elif cmd == "route":
        route()
    else:
        print(__doc__)
