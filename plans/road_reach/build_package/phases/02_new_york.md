# Phase 2: New York's road km

All 62 counties of New York, the file in the repo, and its checks.

**Read first:** [checks.md](../../checks.md), all of it, and "One county at a time" in [method.md](../../method.md).

## Tasks

- **T2.1 All counties.** `build.sh NY`, with `run_in_background`, as "Long steps" in the workflow says. It takes about
  two hours. Broome's rows from phase 1 are kept, unless `roads/build.py` changed since in a way that can change a row,
  as T1.6 says. If a county's box runs out of memory, split its areas in two halves by longitude, each with its own
  box, and say so in the report. If a half runs out of memory too, stop, as the workflow says.
- **T2.2 Checks R1 to R4 and R10** in `data/state_checks.py`, for every state that has a road file, with the names and
  style of its other checks, so that `make check_data` runs them. They read only files: the road file, the tract
  file, and the sites as their loaders read them.
- **T2.3 What to look at, R6 to R9.** The build step wrote R6's middle ratio and the lists of R7 to R9 into the cache,
  as `road_km_ny_lists.txt`. Look at the ten biggest of each on OpenStreetMap's map in Chrome, at the point: water, a
  mountain, a missing road, or a remote place? A sentence each into `tmp/after/ny_roads.md`.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C2.1 | Built | The build says that it's done. `roads/built_data/road_km_ny.csv` has its rows, and its size is in the report |
| C2.2 | R1 to R4 and R10 | S3 for `NY`: they pass, and the checks that failed in `tmp/before/checks.txt` fail the same way, and no others |
| C2.3 | R5 (once) | The build printed, for every county, that its areas of R5 have the same nearest pharmacy: 186 of 186, three for each of the 62 counties |
| C2.4 | R6 | The middle ratio is from 1.1 to 1.6 |
| C2.5 | R7 to R9 (once) | Each list was read, and the ten biggest of each have their sentence in `tmp/after/ny_roads.md` |
| C2.6 | Time and memory (once) | The build's seconds for each county, and the most memory any step used, which is under 6 GB |
| C2.7 | Tests | S1 |
| C2.8 | Independent review (once) | S4 |
| C2.9 | The numbers (once) | S5: from the road file, the tract file and the pharmacy file, its own count of the areas with no row and of those with no pharmacy row, no candidate row as far as its area's pharmacy row, every row at least the straight line, and Broome's share of people whose pharmacy row is within 5 km. They agree with the build's counts and with C1.4, to the person |
| C2.10 | Clean | S6 |

## Rounds

At least 2.

- **Round 1: It works.** T2.1 to T2.3. Checks C2.1 to C2.7. If the build breaks off, the turn's report says which
  counties are done, and the next turn starts it again.
- **Round 2: It's right (independent).** S4 and S5. Checks C2.2, C2.4, C2.7 to C2.10.

## Commits

`Build New York's road distances`, `Check every state's road distances with its data`.
