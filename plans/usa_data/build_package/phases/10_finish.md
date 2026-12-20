# Phase 10: The final check and the pull request

Every check again, from a clean start, then the pull request, and the end of the run.

**Read first:** "The end of the run" in [workflow.md](../workflow.md), and "After the run" in
[handoff.md](../handoff.md).

## Tasks

- **T10.1 The last run-through.** Stop the database, delete W, and start again with nothing but the tools: `db.sh`,
  `up.sh`, `load.sh` with only `NY`. Then every check of phases 1 to 9 that isn't marked "once", with its real output.
  If one fails, fix it, commit, and run it again, with every check that the fix could affect. This may take several
  turns.
- **T10.2 Git.** `git status` is clean. `git push origin worktree-usa-data`.
- **T10.3 The pull request.** `gh pr create --repo NC-28/mobile-vaccination-planner --base master --head worktree-usa-data`,
  titled `Build the data of every state, with New York on the national sources`. Its text, in plain English: what's new,
  how it was checked (the main numbers), what changes for New York, that the live database isn't loaded yet, and a link
  to `plans/usa_data/build_package/handoff.md` for what's left. No co-author or attribution line.
- **T10.4 Its checks.** Wait until GitHub has the checks of the pull request: the tests (`build`) and both deployments
  of Vercel's preview. `gh pr checks <number> --repo NC-28/mobile-vaccination-planner`.
- **T10.5 The end.** "The end of the run" in the workflow, in its order: the tracker and the last commit, C10.6 to C10.8
  in the worktree, `ExitWorktree` with `keep`, item 14 into `COMPLETION_TASKS.md`, C10.9, and the final report.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C10.1 | Tests | S1 |
| C10.2 | The site | S2 |
| C10.3 | Every state | S3 without codes, with the same results as in states.md |
| C10.4 | From a clean start | `load.sh` into an empty database, then `county_numbers.py --counts`: 5,411 areas, and the counts of vaccination sites and candidate sites of the files |
| C10.5 | Broome | `county_numbers.py 36007`: before 77.35, and after 93.67 or what phase 5 found and explained |
| C10.6 | Git | In the worktree: `git status` is clean, and `git ls-remote --heads origin worktree-usa-data` gives `git rev-parse HEAD` |
| C10.7 | The pull request | It's open, and `gh pr checks` shows every check as passed |
| C10.8 | Nothing left running | Port 27128 is free, and W is gone, or the report says that deleting it was refused |
| C10.9 | The tracker | After `ExitWorktree`: item 14 in the main folder's `COMPLETION_TASKS.md` has the boxes of the worktree's `plans/usa_data/build_package/state/tracker.md`, all ticked. Both counts are printed |

## Rounds

At least 2.

- **Round 1: The run-through.** T10.1 and T10.2. Checks C10.1 to C10.6.
- **Round 2: The pull request and the end.** T10.3 to T10.5. Checks C10.6 to C10.9, then the final report.

## Commits

Only fixes from the run-through, each with a line that says what it fixes.
