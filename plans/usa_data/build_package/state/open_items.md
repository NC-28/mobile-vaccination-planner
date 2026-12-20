# Open items

**Status, 2026-12-20, after turn 38:** phases 0 to 4 are done, and phase 5's rounds 1 to 5. Next is phase 5,
round 6, the last allowed. Nothing runs, the run's database is stopped with its files kept, and 38 of the 90 turns
are used.

## Next

Phase 5, round 6, the last the workflow allows: round 5's S4 findings 6, 7 and 8: the built files read with the
pharmacy build step's `ENCODING`, the test of checks 9 and 10 with its sentence written out and its far county
picked by distance, and typed cases for a college that's only an office and one that's closed. Then the tests, the
wiki and S4 again. The phase started at 54f02ed.

C5.1, C5.2 and C5.4 can't pass within the rules: the plan's ranges don't fit what the sources hold, as rounds 1 to 5
show. If they're still open after round 6, the run stops, as goal.md says, for the owner's decision, such as accepting
the measured numbers with their reasons, or allowing more tries of Overpass for the 9 states without community
centers.

1. If it's a new session: "Start of a run" in the workflow, with `tests.sh candidate_sites data` and `npm test` in
   `frontend/`. At the end of round 5: 53 passed in `candidate_sites`, 117 in `data`, 1425 in all, and 578 in the
   frontend. S1 takes about 9 minutes, so the Bash tool moves it to the background: wait for its notice, and start
   S4 only after S1 has passed.

## Important, still open

| Found in | What | For |
| --- | --- | --- |
| Phase 5, rounds 1 to 5 | C5.1: 10,732 community centers with a name, under 12,200. 9 states went without, since Overpass's first server was at capacity and its second gave errors; and nationally 1 in 5 have no name, not the 1 in 13 the range assumes, so all 51 states would give about 11,700 | The owner, since no fix within the rules exists; else the run stops after round 6 |
| Phase 5, rounds 1 to 5 | C5.2: 477 schools in a detention center, against 607. The plan's own words find no more | The owner, since no fix within the rules exists; else the run stops after round 6 |
| Phase 5, rounds 1 to 5 | C5.4: 109 schools over 100 km from every area of their county: 103 in Alaska, 88 of them from any area, and 6 remote ones in Utah | The owner, since no fix within the rules exists; else the run stops after round 6 |

## Waiting for a later phase

| What | Found in | For | Why it waits |
| --- | --- | --- | --- |
| A look by hand at 3 counties that are new against the 185 of `states.md` without a pharmacy: Monroe (IA), Owsley (KY), Mineral (NV) | Phase 3, round 1 | Phase 8 | T3.9: the look by hand waits until the county's state is prepared |
| Check 6 fails in 38 states: 350 pharmacies over 5 km from the other source's position are still unsure | Phase 3 | Phase 8, which writes each state's failures into `states.md` | The phase caps the work by hand at 30 |
| Check 3 under 95%: Mississippi, 619 of 654; Montana, 221 of 234 | Phase 3, round 1 | Phase 8, as above | C3.5 allows up to 3 states. Rural addresses on numbered highways that neither the Census nor the search finds |
| Overpass's second server was down in phase 0 | Phase 0, round 1 | Phase 5, whose places come from Overpass | Phase 3 needed only the first server |
| S1 takes 713 seconds since phase 5, against 231 at the start (C0.4). Since phase 4, 304: `data/tests/test_loaders.py`, `access/tests/test_baseline.py`, `deployments/tests/conftest.py`, and the server's `test_access.py`, `test_deployments.py`, `test_sites.py` and `test_swagger.py` read the whole pharmacy file. `test_a_site_in_a_very_wide_county` takes Clark County's pharmacy from it: Nevada is among `TEST_STATES`; it also types 'NV' apart from `CLARK`, and runs for candidate sites too | Phase 4, rounds 1 and 3 | Phase 6, T6.2 and C6.2 | C6.2 allows a quarter more than C0.4. The loader's own tests read only `TEST_STATES` since round 3 |
| `README.md`'s Data sources, `ARCHITECTURE.md` and `docs/data/geospatial_design.md` still name the Medicaid list. `README.md` line 390. In `geospatial_design.md`, lines 16, 28, 62, 65 and 195-204 (the Rite Aid skip at 195) describe the 10 km strip and the Medicaid list, and line 222 only the county's center, which T9.6's search wouldn't find; `ARCHITECTURE.md` line 166 | Phase 4, rounds 1 to 3 | Phase 9, T9.1 to T9.3 and T9.6 | Phase 4 changes only the lines that T4.4 names, and those that describe the pharmacies to people |
| `frontend/src/testdata/vaccinationSites.json` and the example page hold the live API's Broome sites from the Medicaid list | Phase 4, round 3 | The owner, after loading the live database; phase 10's final report names it | They're the live API's answers, saved as they came, and the live API serves the Medicaid list until then |

## Minor, left open, and why

| Phase, round | What | Why it stays |
| --- | --- | --- |
| 2, round 2 | A stop in the middle of reading the registry reads that file again from its start | No standard-library way goes on in the middle of a compressed stream without saving the file, which the phase forbids. One pass takes about 53 s |
| 2, round 2 | A Rite Aid store's name gives way to its legal name, which the plan doesn't say | Without it, C2.5 fails for 2 open Walgreens stores whose only shop name is "Rite Aid". The reason is in `pharmacies.md` and the wiki |
| 2, round 2 | The address's second line isn't used | As in round 1: the search and the Census use the first line |
| 2, round 2 | The registry's rows of persons stay in the cache in `tmp/` | Rule 1's count needs them. They never go into the repo |
| 2, round 4 | A tie between shop names picks an old name, such as "SCHNUCKS PHARMACY" for 67 CVS stores | A better tie-break is the owner's call. A name changes nothing in who has access. In `pharmacies.md` as a weak spot |
| 3, round 3 | Four corrections cite the Census's page and one the supplier list's | The reason is the exact match in the right town against a point in another, which those pages show |
| 3, round 3 | The choice of the 30 by hand uses stand-ins for the people who would gain or lose access | They're written in the script that chose them, `tmp/tools/by_hand.py` |
| 3, round 6 | The test of `by_address()` and `build.py` type the keys 'street' and 'zip' of the supplier list's cache | The seventh round was allowed only for the fix in `same_street()` |
| 3, round 6 | `_street_words()` has one caller | The same |
| 3, round 6 | `SAME_KM`'s comment names only the rule for disagreements, though `by_address()` uses it too | The same |
| 3, round 7 | `same_street()` takes no account of directions when a street has a name of its own, so about 9 answers for a street sit on its other half, 0.3 to 2 km off, such as 905 and 102 S PIERCE ST, Alma GA, at North Pierce Street | T3.5 takes an answer for the street, whose point can be anywhere along it. Outside the seventh round's allowance |
| 3, round 7 | A street of only a type and a direction, such as PARKWAY N, now equals North Street | The 6 such rows have the right road today |
| 3, round 7 | Check 6 reads the rounded `apart_km`, so 5.01 to 5.04 km reads 5.0 and passes: 4 rows | No state's result changes. The file keeps 0.1 km, as T3.8 says |
| 3, round 7 | An address missing from a Census answer is sent again only on the next run, which the run doesn't say | None is missing in the cache. Outside the allowance |
| 3, round 7 | `supplier_positions()` asks for the count on every run, so a build can't finish offline, and rows added during a build may be missed | The refresh note deletes the supplier list's pages |
| 3, round 7 | The `why` of correction 1750089686 is the supplier list's dataset page, which doesn't show the pharmacy | Outside the allowance |
| 3, round 7 | A run can end up to 30 s past `TIME_LIMIT` | Still under the tool's 10 minutes |
| 4, round 2 | No test holds a unit's base to the 100 km limit | So before this phase, and the phase's break names a site |
| 4, round 2 | `_check()` reads all of a county's areas, and the unit's check asks for the nearest area, even when a center is near enough | An add is rare, and phase 6 indexes `county_fips` |
| 4, round 3 | Two tests read an area's `state_fips` with `counties_qry.STATE_FIPS` | The areas have no constant of their own for it, and a wrong name fails at once |
| 4, round 4 | `test_a_site_exactly_at_the_limit` goes past T4.5 | Round 2's break showed that no other test holds the limit |
| 4, round 4 | `bad_changes`'s far place in `vaccination_sites/tests/test_query.py` is chosen by the old rule | It's over 100 km from the site's county and its areas too, and the limit test holds the areas' half |

## Checks that fail on purpose

Check 6 in 38 states, and check 3 in Mississippi and Montana: see "Waiting for a later phase". `data.state_checks`
exits with 1 while they fail.

## Limits used

| Source | Used | At most | Left |
| --- | --- | --- | --- |
| OpenStreetMap's search | 2,711 searches | 3,000 | 289 |
| The web, for corrections by hand | 91 by the run's count; the reports name 87 (81 in phase 3, round 1, and 6 in round 4) | 100 | 9 |
| The registry's lookup service | None | 50 | 50 |
| Overpass | All 51 states from the first server, none without | 4 tries on each server, for each state | |
