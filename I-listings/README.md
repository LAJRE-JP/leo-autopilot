# I-listings — ielove CLOUD rental listings

Segment I. Keeps AJRE rental listings on ielove CLOUD accurate, fresh and findable (JA/EN).

- Subagent: `listings-ielove` (`.claude/agents/listings-ielove.md`)
- Autonomy: 2 — drafts prepared, Leo approves before any live listing changes
- Rules: `listings:` in `config/rules.yaml`

## Listing flow
1. Find listings matching `listings.search`.
2. Keep only listings that may be advertised (広告可 flag, AD/手数料 keyword in the broker terms, or recorded consent); record source and evidence in `sources.csv`.
3. Improve title, JA/EN description and tags for Google SEO on Leo's own website (`listings.seo_target`).
4. Generate an ielove-format import CSV in `exports/`.
5. Post a review request via `core.queue`. After approval Leo uploads it, or the agent uploads via browser if Leo says so in the approval.

CSV import is the main route. Browser automation only for changes CSV cannot handle. Every live change needs approval and is logged in `changes.csv`.

## Audit (`listings.audit`)
- Audit existing listings from Leo's ielove CLOUD CSV export in `imports/`: missing fields, photo count and order, description length and keywords, last update date, EN version. Improvements posted as review requests.
- Report: inquiries per listing, response time, listings with views but no inquiries.

## Sources
Set in `listings.sources`. Search conditions in `listings.search` (no search until `areas` and `rent_max` are set).
- **ielove BB** (primary): agent searches by browser automation, keeps only listings that may be advertised (step 2).
- **itandi BB** (primary, https://itandibb.com/top): same as ielove BB.
- **REINS** (secondary): read-only automated search with Leo's ID, on Leo's PC, capped at `listings.reins_monthly_access_cap` page loads a month. Leo's downloads in `imports/reins/` are also processed. Listings with no 広告可 flag or keyword match (`listings.ad_permission_keywords`) get a drafted consent request to the broker (元付/仲介/代理). Imported only after consent is recorded.
- Every listing is recorded in `sources.csv` (source, source ID, ad permission, date checked, import status).
- ielove CLOUD import prepared as CSV in `exports/`. Applied only after approval.

## Hard rules
- Accurate information only.
- Only listings with ad-permission evidence (step 2) are published.
- No おとり広告 (不動産の表示に関する公正競争規約).
- Contracted ielove BB listings are removed automatically by ielove. itandi BB and REINS listings are re-checked daily and unpublished when no longer available.

## Files
- `inbox/` — Leo's answers (read at session start)
- `outbox/` — requests to Leo
- `changes.csv` — log of every applied listing change
- `sources.csv` — source and ad-permission status per listing
- `exports/` — ielove import CSVs for review
- `imports/` — Leo's ielove CLOUD CSV export (for the audit)
- `imports/reins/` — REINS downloads from Leo (not committed to git)
