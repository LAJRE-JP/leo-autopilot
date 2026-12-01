# ERRORS — lessons from tasks that took 2+ attempts

Format: task type / what failed / what worked / lesson

data fetch / Yahoo Finance blocked from the Claude cloud workspace (proxy 403) / GitHub-hosted datasets loaded fine / run market-data jobs on the server or local machine, not in the cloud chat workspace

git commit / git not installed on Leo's PC, so the first commit attempt failed; after install, `git add <paths>` commit also included 6 b-income renames (segments/b-income → B-income) not shown in `git status --short` beforehand / installed Git for Windows, refreshed PATH from registry in the shell / after `git add`, run `git diff --cached --stat` and check it before committing

git push / push from the Claude cloud session to LAJRE-JP/leo-autopilot failed with 403 (Claude GitHub App not installed, read-only access); B-income rules.yaml fix was stuck locally / Leo installed the Claude GitHub App on the repo, then the push succeeded / before a cloud session commits, check write access; if missing, hand Leo a patch file and the install link instead of retrying
