# I-listings — ielove CLOUD rental listings

Segment I. Keeps AJRE rental listings on ielove CLOUD accurate, fresh and findable (JA/EN).

- Subagent: `listings-ielove` (`.claude/agents/listings-ielove.md`)
- Autonomy: 2 — drafts prepared, Leo approves before any live listing changes
- Rules: `listings:` in `config/rules.yaml`

## Loops
- Weekly audit: missing fields, photo count and order, description length and keywords, last update date, EN version. Score each listing and draft improvements (title, JA/EN description, feature tags, photo order).
- Review: drafts posted as review requests via `core.queue`. Applied only after approval (CSV import if available, otherwise browser automation).
- Daily: flag contracted (成約済) listings still published; post as urgent alert.
- Weekly report: inquiries per listing, response time, listings with views but no inquiries.

## Sources
Set in `listings.sources`. Search conditions in `listings.search` (no search until `areas` and `rent_max` are set).
- **ielove BB** (primary): agent searches by browser automation, keeps only 広告可 listings.
- **itandi BB** (primary, https://itandibb.com/top): same as ielove BB.
- **REINS** (secondary): Leo downloads search results into `imports/reins/`. Agent processes them and lists properties that need an ad-permission check with the listing broker. Imported only after permission is confirmed.
- Every listing is recorded in `sources.csv` (source, source ID, ad permission, date checked, import status).
- ielove CLOUD import prepared as direct import from BB if supported, otherwise CSV. Applied only after approval.

## Hard rules
- Accurate information only.
- Only 広告可 listings are published.
- No おとり広告 (不動産の表示に関する公正競争規約).
- Contracted listings removed within `listings.remove_contracted_within_days`.

## Files
- `inbox/` — Leo's answers (read at session start)
- `outbox/` — requests to Leo
- `changes.csv` — log of every applied listing change
- `sources.csv` — source and ad-permission status per listing
- `imports/reins/` — REINS downloads from Leo (not committed to git)
