# leo-autopilot

Automation for Leo's income and investing strategies. One root, one folder per segment, one control tower that talks to Leo.

```
leo-autopilot/
├── CLAUDE.md, MEMORY.md, ERRORS.md
├── config/rules.yaml     all rules, limits, autonomy levels
├── core/                 shared code: config, guard (approval + kill switch), queue (requests)
├── A-capital/            savings split, index + J-REIT auto-buy (tracked)
├── B-income/             income portfolio: BDCs, REITs, covered-call ETFs
├── C-trading/            trading lab: backtests, signals, journal
├── D-property/           property scout
├── E-content/            SNS + article monetization
├── F-service/            service business back office
├── G-products/           products and SaaS (later)
├── H-control/            control tower: INBOX.md, DECISIONS.md, digest/
└── I-listings/           ielove CLOUD rental listings: audits, SEO, contracted removal
```

Each segment folder has `outbox/` (requests to Leo) and `inbox/` (Leo's answers).

| Segment | Subagent | Autonomy now |
|---|---|---|
| A-capital | control-tower (tracks) | bank/broker settings |
| B-income | income-portfolio | 2 |
| C-trading | trading-lab | 1 |
| D-property | property-scout | 1 |
| E-content | content-media | 2 |
| F-service | service-ops | 2 |
| G-products | control-tower (tracks) | later |
| H-control | control-tower | 3 (reporting only) |
| I-listings | listings-ielove | 2 |

Autonomy: 1 = alerts only · 2 = prepared, Leo approves · 3 = automatic within limits.

## How Leo works with it
1. Read `H-control/INBOX.md` (or the daily digest on your phone).
2. Answer in `H-control/DECISIONS.md`: `B-001: approve`.
3. The control tower routes answers back; segments continue.

Commands:
```
python -m core.queue post B-income question "Which BDCs to include?"
python -m core.queue collect     # rebuild INBOX.md
python -m core.queue route       # send DECISIONS.md answers to segment inboxes
```

## Setup
1. Unzip, `git init`, first commit. Open in VS Code.
2. `cp .env.example .env` and fill in keys (broker keys trade-only).
   `ANTHROPIC_API_KEY` is optional — only for unattended scheduled jobs that call Claude (pay-per-use API billing). Leave it empty when running Claude via the Claude Code chat panel (covered by subscription).
3. `python -m pip install -r requirements.txt`

## Parallel sessions (one per segment)
```
git worktree add ../la-B -b seg/B-income
git worktree add ../la-E -b seg/E-content
git worktree add ../la-C -b seg/C-trading
```
Open each folder in its own VS Code window and run `claude`. Keep the main window for the control tower.
Each session works only inside its own segment folder. Merge one branch at a time.

## Cloud scheduling
Build and test locally. Scheduled jobs run on GitHub Actions (`.github/workflows/`). Times are UTC.

| Workflow | Schedule | What it does |
|---|---|---|
| `queue.yml` | every 2 hours | `core.queue route`, then `collect` (updates `H-control/INBOX.md`) |
| `b-monitor.yml` | hourly 14:00–21:00, Mon–Fri | `B-income/monitor.py`; commits `data/b-income/` and `logs/alerts.log` |
| `daily-pull.yml` | 21:30 daily (06:30 JST) | refreshes prices for B-income holdings; runs `I-listings/contracted_check.py` only if it exists |

- Every workflow can also be run by hand: Actions tab → workflow → Run workflow.
- Changed files are committed back as `auto: <job> <date>`, only if something changed. Run `git pull` before working locally.
- All three share one concurrency group, so no two runs overlap.
- Keys come only from GitHub Secrets (Settings → Secrets and variables → Actions → New repository secret): `MARKET_DATA_API_KEY`, `NOTIFY_CHANNEL`, `NOTIFY_TOKEN`, `NOTIFY_EMAIL_FROM`, `NOTIFY_EMAIL_TO`, `SMTP_HOST`, `SMTP_PORT`. No broker or Anthropic keys are given to these jobs.
- Alerts by email: `NOTIFY_CHANNEL=email`, Google Workspace SMTP (`smtp.gmail.com:587`, app password in `NOTIFY_TOKEN`). The same alert is emailed at most once per day; all alerts are still logged.
- Minutes (estimate, unconfirmed): queue ~360 + b-monitor ~352 + daily-pull ~60 = ~770/month. Budget: under 1,000. Counts only for a private repo.
- Unconfirmed: Yahoo may block or rate-limit GitHub runners. `logs/killed.json` (kill switch) does not persist between cloud runs.

## Build order
1. A + H — auto-transfers set in bank/broker; control tower inbox and digest
2. B — income backtest, then monitoring
3. E — content pipeline
4. C — backtest first, then Level 1 alerts
5. D, F, then G
