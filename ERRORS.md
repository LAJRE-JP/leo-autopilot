# ERRORS — lessons from tasks that took 2+ attempts

Format: task type / what failed / what worked / lesson

data fetch / Yahoo Finance blocked from the Claude cloud workspace (proxy 403) / GitHub-hosted datasets loaded fine / run market-data jobs on the server or local machine, not in the cloud chat workspace

git commit / git not installed on Leo's PC, so the first commit attempt failed; after install, `git add <paths>` commit also included 6 b-income renames (segments/b-income → B-income) not shown in `git status --short` beforehand / installed Git for Windows, refreshed PATH from registry in the shell / after `git add`, run `git diff --cached --stat` and check it before committing
