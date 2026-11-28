# leo-autopilot — instructions for Claude Code

## Start of every session
1. Read `MEMORY.md` (past decisions) and `ERRORS.md` (lessons) before doing anything.
2. Read `config/rules.yaml` — all limits and rules live there. Never hardcode a limit elsewhere.

## Working rules
- Respond in English. Lead with the conclusion. Flat, simple tone.
- Change only what was asked. Suggest improvements at the end, do not apply them.
- Before any change spanning multiple files or structure: list changes, reasons, scope; wait for approval.
- Before destructive actions (delete, overwrite, dependency removal, DB writes, deploy, live orders, publishing): stop, list impact, get explicit go-ahead in the current message.
- Flag unconfirmed facts, figures and API behaviour as unconfirmed.
- Log significant decisions to `MEMORY.md`:
  `## YYYY-MM-DD / Decision / Reason / Rejected alternatives`
- Log any task that took 2+ attempts to `ERRORS.md`:
  `task type / what failed / what worked / lesson`

## Architecture
- `/core` — shared: data fetch, notifications, logging, secrets, request queue.
- `/A-capital` … `/H-control` — one folder per strategy segment at the root, each with `inbox/` and `outbox/`.
- `/config/rules.yaml` — every rule, limit and autonomy level.
- Deterministic Python does the work. Claude is called only for summaries, drafts, reviews, anomaly checks.
- One subagent per segment in `.claude/agents/`. `H-control` (control tower) is Leo's single point of contact.

## Request protocol
- Segments never stop to ask Leo. They post a request (`python -m core.queue post <segment> <type> "<title>"`) to their `outbox/`, fill in options + recommendation, and continue other work.
- Types: question, review, approval, feedback, alert. Alerts are urgent.
- The control tower collects all outboxes into `H-control/INBOX.md`, Leo answers in `H-control/DECISIONS.md` (`ID: answer`), and the control tower routes answers to each segment's `inbox/`.
- Segments read their `inbox/` at the start of every session.

## Parallel sessions
- Each segment runs as its own Claude Code session in its own git worktree / branch.
- A segment session edits only files inside its own folder.
- Only the control-tower session edits shared files (`core/`, `config/`, `CLAUDE.md`, `MEMORY.md`, `ERRORS.md`, `.claude/`), and only after Leo approves.
- Merge one segment branch at a time into main.

## Safety (non-negotiable)
- Broker API keys: trade-only, never withdrawal permissions.
- No margin, no shorting, no borrowed money unless `rules.yaml` is changed by Leo.
- Live orders and public posts require approval while a segment's `autonomy` is below 3.
- Kill switch: if any limit in `rules.yaml` is breached, stop the segment and alert. Never auto-resume.
- Secrets only in `.env` (never committed).
