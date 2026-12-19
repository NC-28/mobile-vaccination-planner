# Phase 7: Pilot in Connecticut and West Virginia

The two pilot states are turned on in the run's own database, and everything is tried there: the checks, a campaign
from start to finish, and how long the biggest counties take.

**Read first:** "Phase 5: Pilot" in [rollout.md](../../rollout.md), and [checks.md](../../checks.md), all of it.

| State | Why this one |
| --- | --- |
| Connecticut | It has an official list to compare with, and the planning regions that can go wrong |
| West Virginia | Its addresses are the hardest to find: if it works there, it works anywhere |

## Tasks

- **T7.1 Turn them on, in the run's database only.** `NY`, `CT` and `WV` in `areas/states_on.txt`, then `load.sh`.
  This is never committed.
- **T7.2 Every check.** S3 for `CT WV`, the official lists of T3.10 for Connecticut, and "Does the result make sense"
  of checks.md for both states. Fix what fails, within the rules: corrections by hand for pharmacies, as in T3.6. Then
  the checks again.
- **T7.3 A campaign from start to finish.** `pilot.py 09003` (Hartford County) and `pilot.py 54039` (Kanawha County):
  two mobile units, a campaign, optimize, a scenario with 500 doses, the route, and all of it deleted again.
- **T7.4 Speed.** With California, Illinois, Texas and Arizona on as well, for this task only:
  `county_numbers.py 06037 17031 48201 04013 --sites 100 --doses 100000`, once with `--radius 5` and once with
  `--radius 1`.
- **T7.5 What it took.** Into `tmp/after/pilot.md`: what had to be fixed by hand, how long that took, and what that
  means for the other 48.
- **T7.6 Back.** Only `NY` in `states_on.txt`, then `load.sh`.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C7.1 | Every check of both states (once) | S3 for `CT WV` exits with 0 |
| C7.2 | Connecticut's official list (once) | As C3.7 |
| C7.3 | The results make sense (once) | The five counties of each state with the lowest and the highest share within 5 km, with a sentence each on why |
| C7.4 | A campaign in Hartford (once) | `pilot.py 09003`: every step answers 200, 201 or 204. Optimize picks sites if anyone lacks access. The route has visits. Nothing of it is left in the database afterwards, but the signing key that logins need |
| C7.5 | A campaign in Kanawha (once) | The same for `54039` |
| C7.6 | Speed (once) | Los Angeles at most 3 seconds at 5 km, and at most 30 at 1 km (0.8 and 10.6 on 2026-12-17, with the supplier list's pharmacies) |
| C7.7 | Back to New York (once) | 5,411 areas. `git diff areas/states_on.txt` shows nothing |
| C7.8 | Tests, if anything changed (once) | S1 |
| C7.9 | Independent look at the results (once) | S5: for both states, the lowest and highest counties again, from the files, with the run's sentences next to them |

## Rounds

At least 2.

- **Round 1: It works.** T7.1 to T7.6. Checks C7.1 to C7.8.
- **Round 2: A second look (independent).** S5, and S4 if code changed. Checks C7.1, C7.3, C7.7 and C7.9.

## Commits

Only if corrections were made: `Correct pharmacy positions found in the pilot`.
