# ERRORS — lessons from tasks that took 2+ attempts

Format: task type / what failed / what worked / lesson

data fetch / Yahoo Finance blocked from the Claude cloud workspace (proxy 403) / GitHub-hosted datasets loaded fine / run market-data jobs on the server or local machine, not in the cloud chat workspace

git commit / git not installed on Leo's PC, so the first commit attempt failed; after install, `git add <paths>` commit also included 6 b-income renames (segments/b-income → B-income) not shown in `git status --short` beforehand / installed Git for Windows, refreshed PATH from registry in the shell / after `git add`, run `git diff --cached --stat` and check it before committing

git push / push from the Claude cloud session to LAJRE-JP/leo-autopilot failed with 403 (Claude GitHub App not installed, read-only access); B-income rules.yaml fix was stuck locally / Leo installed the Claude GitHub App on the repo, then the push succeeded / before a cloud session commits, check write access; if missing, hand Leo a patch file and the install link instead of retrying

git push from local PC / push rejected because GitHub Actions had added ~50 auto commits; pull was also blocked by untracked local files (data/b-income/, logs/alerts.log) that differ from tracked remote copies / remove or back up those local files, stash uncommitted work, `git pull --rebase`, keep both sides of MEMORY.md append conflicts in date order, push, then `git stash pop` / always `git fetch` and check `git log HEAD..origin/main` before committing locally, because Actions commits to main all day

rule research / blocked REINS automation by citing a ~2014 東日本レインズ newsletter and search snippets, cited the wrong file, argued before reading the current binding rules; Leo produced the current 利用規程 (令和4) and 細則 (令和3), which contain no such ban / read the full current binding text, quoted article by article / before using any rule in an argument, read the current binding version in full and check its date; treat newsletters and other regions' rules as context only

page capture / explore.py saved form-field values, so the REINS password was written to data/i-listings/explore and shown in tool output; first fix stashed values in a data- attribute, which page.content() still saved / blank inputs and hold the values in a JS Map on window while saving, then restore; tested with a dummy password / never record input values when saving pages; test any redaction with a dummy secret before running against a real login

REINS page reading / 4 attempts to open the 規程・ガイドライン page and two notices by automation failed: direct request 403, new tab "ページを閲覧する権限がありません", notices never rendered; 21 of 1,000 monthly page loads spent / asked Leo to save them as PDF / REINS keeps the login per tab and its notices open in-page by script; after 2 failed tries on REINS, stop and ask Leo instead of spending more of the access cap
