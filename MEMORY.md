# MEMORY — decision log

## 2026-11-28 / Build leo-autopilot as one repo with one segment per strategy (A–H)
Reason: Separate segments keep rules, permissions and failures isolated; shared core avoids duplicate code.
Rejected alternatives: One general AI agent doing everything (non-deterministic, hard to test); separate repos per segment (duplicated plumbing).

## 2026-11-28 / Segments at repo root (A-capital … H-control) with one control tower as Leo's single contact
Reason: One parent root is easier to navigate; a shared request queue (outbox → INBOX.md → DECISIONS.md → inbox) lets segments run in parallel without stopping to ask, and gives Leo one place to answer.
Rejected alternatives: Nested `segments/` folder; each segment session asking Leo directly (interrupts, scattered answers).

## 2026-11-28 / Rules decide, Claude advises
Reason: Rule-based signals are testable and repeatable; LLM judgment is used for research, summaries and review.
Rejected alternatives: Letting Claude make discretionary buy/sell calls in the loop (no way to backtest an edge).

## 2026-11-28 / Trading starts at autonomy 1, capped at ¥100k, no margin or shorting
Reason: Historical data showed 300%/13-month targets need leverage with high ruin risk.
Rejected alternatives: Leveraged strategy aiming for 300% by end of 2027.

## 2026-11-28 / Add Segment I (ielove listings) at autonomy 2; Anthropic API key optional
Reason: Listing quality and freshness drive portal SEO and leads; approval gate and おとり広告 rule protect the license. API key only needed for unattended Claude calls.
Rejected alternatives: Fully automatic listing edits; requiring an API key from the start.
