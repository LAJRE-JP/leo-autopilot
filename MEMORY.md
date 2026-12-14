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

## 2026-11-28 / Run scheduled jobs on GitHub Actions (queue every 2h, B monitor hourly in US hours on weekdays, daily pull 21:30 UTC); commit results back; alerts.log and data/b-income/ tracked in git
Reason: No server to maintain, manual runs from the Actions tab, results visible in git history. Estimated ~770 min/month, under the 1,000 budget. Shared concurrency group prevents overlapping runs and push races.
Rejected alternatives: Small cloud server with cron (cost and upkeep); local Task Scheduler (PC must be on); keeping data/ and logs/ fully ignored (cloud alerts would be lost after each run).

## 2026-11-28 / Alerts sent by email via Google Workspace SMTP (app password); same alert emailed at most once per day
Reason: Leo chose email; smtplib needs no new dependency; daily dedupe stops repeated alerts from hourly jobs flooding the inbox (b-monitor would send ~48/day now).
Rejected alternatives: Email every alert (too many); LINE/Slack/Pushover (not chosen).

## 2026-11-30 / Segment D criteria set: cash-flow goal, ≥10% gross, ≥7% net, whole buildings ≥4 units, 新耐震 (permit from 1981-06), within 法定耐用年数, ≤10 min walk, near Tokyo (Tama, Saitama, Chiba, Kanagawa); 20% down + 8% costs, LTV ≤80%, DSCR ≥1.3, positive cash flow at 4% stress; available cash ¥500k → max price ¥1.78M; autonomy 1
Reason: Leo's goal and limits; loan term capped at remaining useful life so old buildings fail on cash flow rather than a hard age cutoff.
Rejected alternatives: Price-growth goal (central Tokyo ~3.5–5% gross conflicts with 10%); single units (rarely 10% with 新耐震 + remaining life); regional cities (Leo chose near Tokyo).

## 2026-12-01 / Add missing B-income monitor thresholds to rules.yaml (dividend_cut_pct 0.10, dividend_watch_pct 0.05, yield_range_pct [0.03, 0.15], stale_data_days 5)
Reason: monitor.py read four keys absent from rules.yaml, so every run failed with KeyError since 2026-11-28 and all B alerts were off. Values for the first three come from B-income/README; stale_data_days 5 = worst normal price age (4 days, holiday weekend) + 1 day margin.
Rejected alternatives: stale_data_days 3-4 (false alarms on holiday weeks / no margin); 7 (dead feed unnoticed about a week); hardcoding defaults in monitor.py (CLAUDE.md: limits live only in rules.yaml).

## 2026-12-09 / Segment I sources: ielove BB and itandi BB primary (browser automation, confirmed allowed by Leo), REINS secondary (Leo downloads to I-listings/imports/reins/); only 広告可 listings imported to ielove CLOUD; REINS files not committed
Reason: BBs mark ad permission and allow automated search; REINS listings need permission from the listing broker first; REINS data belongs to other brokers and should not be stored on GitHub.
Rejected alternatives: REINS as primary source; automated REINS access; committing REINS downloads to git.

## 2026-12-09 / Segment I search conditions set: 東京都23区, rent ¥90,000–¥300,000, 1K/1LDK, ≤10 min walk, building age ≤40 years, 外国籍可 only; listing audit changed from weekly to daily
Reason: Leo's target market for AJRE rentals. Daily audit catches listings rented or no longer 広告可 within a day (おとり広告 risk) and publishes new BB listings faster.
Rejected alternatives: weekly audit (slower to catch stale listings); daily availability check + weekly quality audit (Leo chose one daily audit).

## 2026-12-09 / Segment I flow per I-001–I-004: find listings matching listings.search → keep only 広告可 (source + permission recorded) → SEO title, JA/EN description and tags for Leo's own website → ielove import CSV in I-listings/exports/ → review request; Leo uploads, or agent uploads via browser if the approval says so. CSV is the main route, browser automation only for what CSV can't do; every live change approved and logged in changes.csv. Audit (listings.audit) uses Leo's ielove CLOUD export in I-listings/imports/. Daily contracted check, contracted_check and remove_contracted_within_days removed; seo_target: own_website added
Reason: ielove CLOUD has CSV export/import (I-001); browser access allowed (I-002); listings publish only to Leo's site, so SEO targets Google there (I-003); ielove removes contracted listings automatically (I-004).
Rejected alternatives: weekly audit from the original request (kept daily per the earlier 2026-12-09 entry); direct BB-to-ielove import (I-001 prefers CSV); browser automation as the main route; keeping a contracted check.

## 2026-12-09 / Segment I: automated REINS search allowed — read-only search and 物件詳細 with Leo's own ID, on Leo's PC, capped at 1,000 page loads a month (listings.reins_monthly_access_cap); nothing published without the 元付's written consent. Replaces the earlier 2026-12-09 "no automated REINS access" part
Reason: The binding 東日本 レインズ利用規程 (第13条 search right, 第14条 limits on use of information) and 利用規程細則 contain no ban on automated search; the 2014–15 newsletter "不正利用" box is explanatory, not a binding rule. Leo decided as the REINS member. The cap is far below the 10,000/month level in 運営細則 第5条. 細則 第6条: 元付 consent in writing in principle.
Rejected alternatives: Manual REINS downloads only (not fully automatic); asking the 機構 first (Leo judged the binding rules sufficient); running REINS on GitHub Actions (REINS login would sit on GitHub).

## 2026-12-09 / Segment I browser jobs run on Leo's PC as a daily scheduled task; ielove's email 2-step code read via Gmail API (read-only, ielove sender only); website cap 1,000 published listings
Reason: ielove needs an emailed 2-step code and REINS login should stay local; Gmail API makes the run unattended. Leo approved overriding the 2026-11-28 "GitHub Actions only" decision for this segment; other segments stay on Actions. Website cannot show more than 1,000 open listings.
Rejected alternatives: GitHub Actions (2-step login, credentials on GitHub); IMAP app password (reads whole mailbox); Leo entering the code by hand (not fully automatic).

## 2026-12-09 / Segment I ad permission: a listing may be advertised if the source flags 広告可, or its broker terms mention AD / 仲介手数料 / 手数料 (listings.ad_permission_keywords), or consent is recorded from the 元付, 仲介 or 代理 holding the landlord contract (listings.consent_from). Evidence saved per listing. Layouts widened to 1R/1K/1DK/1LDK (broad first, narrow later)
Reason: Leo's decision as the REINS member: the 元付 already holds the agreement with the landlord who decides on advertising, so ad-consent liability sits with the 元付 side. Text considered: 規程 第14条第2項 (元付業者の承諾), 細則 第6条 (written in principle; not needed where the 元付 showed consent when registering), 規程 第2条 (元付業者 = member holding the 媒介 contract). Keywords are matched only in text addressed to brokers, so fee tables (e.g. 更新事務手数料) do not count.
Rejected alternatives: written consent for every REINS listing (slow, not automatic); 広告可 flag only (misses listings that offer AD/fees).

## 2026-12-10 / itandi 広告掲載可否 「要連絡」 with 広告費 (AD) shown may be advertised (example: シャンブル四谷 102A/102B, 貸主, AD 1ヶ月); 「不可」 always blocks, even with AD
Reason: Leo: with 取引態様 貸主 the listing comes from the owner directly, and AD 1ヶ月 shows the owner wants it advertised. Consistent with the 2026-12-09 AD keyword rule; no code change needed.
Rejected alternatives: contacting the 元付 before publishing every 要連絡 listing (slow, not automatic).

## 2026-12-10 / Segment I search criteria are soft (listings.search_strict: false) except area (listings.search_hard: [areas], 23区 only for now). Misses and unknown values become review tags; ad permission, availability and the 1,000-listing cap stay hard
Reason: Leo: criteria are preferences, not musts; start broad and narrow later. Area is a business limit (23 wards only).
Rejected alternatives: strict criteria (rejects listings with missing data, e.g. 外国籍可 not shown on itandi detail pages); dropping the re-check entirely (no tags for review).

## 2026-12-14 / Segment A: track Leo's セゾン資産形成の達人ファンド (JP90C0004H04) at tsumiki証券 in A-capital/holdings.yaml; add ¥40,000 as 2 × ¥20,000, funded by credit card points counted as cash
Reason: Global equity fund, not an income holding, so it belongs in A (capital) not B; B's scripts need Yahoo tickers and would raise data_error on a Japanese investment trust. Leo chose tsumiki over Rakuten for now.
Rejected alternatives: B-income/holdings.yaml (breaks monitor/backtest); lump-sum ¥40,000 (Leo chose two buys to spread timing).
