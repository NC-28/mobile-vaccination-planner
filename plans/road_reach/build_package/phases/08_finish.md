# Phase 8: The final check and the pull request

Every check again, from a clean database, then the pull request, and the end of the run.

**Read first:** "The end of the run" in [workflow.md](../workflow.md), and "After the run" in
[handoff.md](../handoff.md).

## Tasks

- **T8.1 The last run-through.** Stop the database, delete `W/db`, and start again with nothing but the tools:
  `db.sh`, `up.sh`, `load.sh` with only `NY`. The engine and the region's roads in W stay. Then every check of phases 1
  to 7 that isn't marked "once", with its real output. If one fails, fix it, commit, and run it again, with every check
  that the fix could affect. This may take several turns.
- **T8.2 Git.** `git status` is clean. `git push origin worktree-road-reach`.
- **T8.3 The pull request.** `gh pr create --repo NC-28/mobile-vaccination-planner --base master --head worktree-road-reach`,
  titled `Measure reach by road`. Its text, in plain English: what's new, how it was checked (the main numbers), what
  changes for New York, that the live database is to be loaded from the worktree before the merge, and a link to
  `plans/road_reach/build_package/handoff.md` for what's left. No co-author or attribution line.
- **T8.4 Its checks.** Wait until GitHub has the checks of the pull request: the tests (`build`), the wiki (`wiki`),
  and both deployments of Vercel's preview. `gh pr checks <number> --repo NC-28/mobile-vaccination-planner`.
- **T8.5 The end.** "The end of the run" in the workflow, in its order: the tracker and the last commit, C8.6 to C8.8
  in the worktree, `ExitWorktree` with `keep`, item 16 into `COMPLETION_TASKS.md`, C8.9, and the final report.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C8.1 | Tests | S1 |
| C8.2 | The site | S2 |
| C8.3 | The data | S3 for `NY` and `CT`, as in C2.2 and C6.1 |
| C8.4 | From a clean database | `load.sh` into an empty database, then `county_numbers.py --counts`: 5,411 areas, and the counts of C0.5 for the others. And with `py.sh`, the count of the collection that `roads/query.py` names: 5,411 records |
| C8.5 | Broome | `county_numbers.py 36007`: "before" as in C4.3 |
| C8.6 | Git | In the worktree: `git status` is clean, and `git ls-remote --heads origin worktree-road-reach` gives `git rev-parse HEAD` |
| C8.7 | The pull request | It's open, and `gh pr checks` shows every check as passed |
| C8.8 | Nothing left running | Port 27138 is free, and ports 8138 and 5238 too. W is gone, or the report says that deleting it was refused |
| C8.9 | The tracker | After `ExitWorktree`: item 16 in the main folder's `COMPLETION_TASKS.md` has the boxes of the worktree's `plans/road_reach/build_package/state/tracker.md`, all ticked. Both counts are printed |

## Rounds

At least 2.

- **Round 1: The run-through.** T8.1 and T8.2. Checks C8.1 to C8.6.
- **Round 2: The pull request and the end.** T8.3 to T8.5. Checks C8.6 to C8.9, then the final report.

## Commits

Only fixes from the run-through, each with a line that says what it fixes.
