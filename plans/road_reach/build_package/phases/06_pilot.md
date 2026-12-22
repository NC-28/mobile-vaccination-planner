# Phase 6: Pilot in Connecticut

Connecticut's road km, built and checked, and the state turned on in the run's own database only, with a campaign
from start to finish. It shows what another state takes.

**Read first:** "Phase 6: Pilot in Connecticut" in [rollout.md](../../rollout.md), and [checks.md](../../checks.md).

Connecticut borders New York, its coast has ferries to Long Island, and its roads are in the same region's file, so
nothing new is downloaded.

## Tasks

- **T6.1 Its road km.** `build.sh CT`, with `run_in_background`. Then the lists of R6 to R9, read as in phase 2, with a
  sentence each for the ten biggest into `tmp/after/ct_roads.md`.
- **T6.2 Turn it on, in the run's database only.** `NY` and `CT` in `areas/states_on.txt`, then `load.sh`. This is
  never committed. Then `county_numbers.py --state CT`.
- **T6.3 A campaign from start to finish.** `pilot.py 09003` (Hartford County) and `pilot.py 09001` (Fairfield County,
  on the coast): two mobile units, a campaign, optimize, a scenario with 500 doses, the route, and all of it deleted
  again.
- **T6.4 What it took.** Into `tmp/after/pilot.md`: the time of each county, the most memory, what had to be fixed,
  and what that means for the other states.
- **T6.5 Back.** Only `NY` in `areas/states_on.txt`, then `load.sh`.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C6.1 | Its checks | S3 for `CT`: R1 to R4 and R10 pass, and the checks that failed in `tmp/before/checks.txt` fail the same way, and no others |
| C6.2 | R5 (once) | The build printed 24 of 24: three areas for each of Connecticut's 8 counties have the same nearest pharmacy |
| C6.3 | R6 to R9 (once) | The middle ratio is from 1.1 to 1.6, and the lists were read, with their sentences in `tmp/after/ct_roads.md` |
| C6.4 | A campaign in Hartford (once) | `pilot.py 09003`: every step answers 200, 201 or 204. Optimize picks sites if anyone lacks access. The route has visits. Nothing of it is left in the database afterwards, but the signing key that logins need |
| C6.5 | A campaign in Fairfield (once) | The same for `09001` |
| C6.6 | Back to New York (once) | `road_km` and `areas` have 5,411 records each. `git diff areas/states_on.txt` shows nothing |
| C6.7 | Tests, if anything changed | S1 |
| C6.8 | The numbers (once) | S5: from Connecticut's road file and tract file, each county's share within 5 km by road, against `county_numbers.py --state CT` |

## Rounds

At least 2.

- **Round 1: It works.** T6.1 to T6.5. Checks C6.1 to C6.7.
- **Round 2: A second look (independent).** S5, and S4 if code changed. Checks C6.1, C6.6 to C6.8.

## Commits

`Build Connecticut's road distances as the pilot`.
