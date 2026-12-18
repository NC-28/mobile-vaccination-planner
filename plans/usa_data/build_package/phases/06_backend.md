# Phase 6: The rest of the backend

Indexes for the many lookups by county, tests that stay quick, and the cost of loading and planning with the data of
the whole country.

**Read first:** [backend_changes.md](../../backend_changes.md), and "Database" and "Loading" in
[storage.md](../../storage.md).

Numbers 7 and 8 of backend_changes.md, the county names with their state and the API's description, aren't part of
this build. They belong to the work that turns other states on, since today's site only shows New York.

## Tasks

- **T6.1 Indexes.** Loading makes an index on `county_fips` for `areas`, `vaccination_sites` and `candidate_sites`,
  where it makes their location index today.
- **T6.2 Quick tests.** Make sure that no test reads every state. Phases 1, 4 and 5 gave the tests a few states: New
  York, Connecticut (planning regions), Nevada (very wide counties), Maryland (a city and a county with one name) and
  DC (one county).
- **T6.3 Loading the whole country.** In the run's database, with every state on for the time of this check: `load.sh`
  from an empty database, then again. Its time and memory. Then back to only `NY`.
- **T6.4 The memory for repeated plans.** `access/cache.py` keeps up to 100 coverage matrices. Measure the biggest one
  (Los Angeles County at 1 km) and what 100 of that size would take. Change `MAX_ENTRIES` only if that's over 300 MB,
  and say why.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C6.1 | Indexes | After `load.sh`, each of the three collections has an index on `county_fips`, and `explain()` of a lookup by county uses it (`IXSCAN`) |
| C6.2 | Quick tests | S1 takes at most a quarter longer than at the start (C0.4) |
| C6.3 | Loading the whole country (once) | From empty: at most 3 minutes and 1.5 GB of memory (`/usr/bin/time -v`). Again: at most 2 minutes, and it writes nothing. On 2026-12-17: 9 and 5 seconds, 460 MB, with a local database |
| C6.4 | Size (once) | `dbStats` of the full load: data and indexes together at most 150 MB (about 85) |
| C6.5 | The cache (once) | The measurement of T6.4, and the decision |
| C6.6 | Back to New York | `load.sh` with only `NY`: 5,411 areas. `git diff areas/states_on.txt` shows nothing |
| C6.7 | Tests | S1 |
| C6.8 | Independent review (once) | S4 |

## Rounds

At least 2.

- **Round 1: It works.** T6.1 to T6.4. Checks C6.1 to C6.7.
- **Round 2: It holds (independent).** S4. Is any test now weaker than before, or does it skip something that only the
  whole data would show? Checks C6.2, C6.6 to C6.8.

## Commits

`Index the county of areas and sites`, `Test the loaders on a few states`.
