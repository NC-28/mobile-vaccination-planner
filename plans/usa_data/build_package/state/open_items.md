# Open items

**Status, 2026-12-20, after turn 44:** phases 0 to 5 are done, and phase 6's rounds 1 and 2. Next is phase 6,
round 3, for two findings that are important by the workflow's rules. Nothing runs, the run's database is stopped
with its files kept, and 44 of the 90 turns are used.

## Next

Phase 6, round 3: the findings of round 2's S4, then S1, S2 at the end of the phase, S6, wiki/check.py, and S4 again
from d3c1f4e (C6.8). Then phase 7.

1. If it's a new session: "Start of a run" in the workflow, with `tests.sh data states access routing` and `npm test`
   in `frontend/`. At the end of round 2: 1431 passed in all in 266 seconds (at most 289 for C6.2), and 578 in the
   frontend. Start S4 only after S1 has passed.

## Important, still open

| Found in | What | The fix planned |
| --- | --- | --- |
| Phase 6, round 2, S4 | `states/tests/test_load.py:58` compares `in_states()`'s filter dict, so it repeats how the code looks; and no test loads sites without codes, the path of `make load_data`, and sees a stray one deleted | A test that loads a small file of real pharmacy rows with codes, keeping another state's site, and without codes, deleting it; the dict test goes |
| Phase 6, round 2, S4 | `wiki/flows/data-load.md:45` holds the seconds and memory measured on this computer in this build | Those words out; the wiki keeps what the code does |
| Phase 6, round 2, S4, minor | `wiki/packages/places.md:40` names the dict test for the deletion; `wiki/testing.md:22` doesn't say that those tests pair the areas of the states that are on with the sites of `TEST_STATES`, true only while `states_on.txt` is within `TEST_STATES`; `raw_sites`'s docstring in `server/tests/test_sites.py:96` | Correct them with the fix above |

## Passed by D4, with their reasons

| Check | Measured | Reason |
| --- | --- | --- |
| C5.1 | 10,732 community centers with a name, against 12,200 to 15,000 | 9 states went without after their 8 tries of Overpass (AL, ME, MS, MT, NH, SD, UT, WI, WY); about 1 in 5 has no name, not 1 in 13, so all 51 would give about 11,600. MN's and DC's answers hold data from May and June 2026 |
| C5.4 | 133 places over 100 km from every area of their county: AK 112, UT 8, CA 5, SD 4, and ID, NV, OR, WY 1 each. The lines are in `tmp/s3_round8.txt` | Each keeps the county its source names, as candidate_sites.md says, and S4 found each school and college in it; an area is one point, its tract's center of population, and these counties are vast, with their people far away |
| C5.2 | 477 schools in a detention center, against 607 | The plan's words match 477 names in the file, 484 anywhere on a line. The 9 states have no community centers, and DC and MN are 15% and 11% under states.md |

## Waiting for a later phase

| What | Found in | For | Why it waits |
| --- | --- | --- | --- |
| A look by hand at 3 counties that are new against the 185 of `states.md` without a pharmacy: Monroe (IA), Owsley (KY), Mineral (NV) | Phase 3, round 1 | Phase 8 | T3.9: the look by hand waits until the county's state is prepared |
| Check 6 fails in 38 states: 350 pharmacies over 5 km from the other source's position are still unsure | Phase 3 | Phase 8, which writes each state's failures into `states.md` | The phase caps the work by hand at 30 |
| Check 3 under 95%: Mississippi, 619 of 654; Montana, 221 of 234 | Phase 3, round 1 | Phase 8, as above | C3.5 allows up to 3 states. Rural addresses on numbered highways that neither the Census nor the search finds |
| Overpass's second server was down in phase 0 | Phase 0, round 1 | Phase 5, whose places come from Overpass | Phase 3 needed only the first server |
| `sources.md` calls the NCES files Latin-1; they're UTF-8 | Phase 5, round 6 | Phase 9 | The plan's slip; the code reads them right |
| Check 10 fails for good in AK, CA, ID, NV, OR, SD, UT and WY: 133 remote places in vast counties, so `make check_data` exits 1 | Phase 5, round 8 | Phase 8, which writes each state's known failures into `states.md` | C5.4 passed by D4 with its reason |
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
| 5, rounds 3 to 6 | A place gets a county of the state its source names, so one that lies across a state line is refused only when its source names another state's county (9 places); a town hall or a Connecticut place across the line gets a far county of its named state, and only check 10 would show it | The plan's rule or this one is the owner's call. The wiki says how it works |
| 5, rounds 3 to 6 | The test of each place takes its reasons from the rule functions | The typed tests hold each rule apart |
| 5, rounds 3 to 6 | `nces_online_schools.csv` holds the 79 schools new since the characteristics that are named online too, which T5.2 doesn't say | candidate_sites.md's rule needs them, and only the build step can tell them. The README and the wiki say so |
| 5, round 6 | `ENCODING` replaced 'utf-8' in the pharmacy build step's own caches too, and `candidate_sites/build.py` reads the characteristics' answers with it | Round 5's S4 asked for the cache reads: the module's own files in its one encoding, the same value |
| 5, round 6 | `vaccination_sites/README.md`'s sentence about running the build again changed in round 5, a side fix | It was wrong, since the build never prints "done", and said the same as the places' README, which round 5 fixed |
| 5, round 7 | One more try of Overpass for the 9 states without community centers would close check 8 there | Each used the 8 tries that the workflow allows, and D4 lifts the limits of checks, not of the sources |
| 5, round 8 | The test of the real files counts a refused place with the kept ones | The refusal has its own test, with the real county file, New York alone and with New Jersey |
| 5, round 8 | The refusal loses real places, such as Pleasant Valley Elem/Jr High in Owyhee ID, whose address is in Oregon: one of the 9 | The plan's rule; the owner's call |
| 5, round 8 | `candidate_sites/build.py` types GeoJSON's own words, 'type', 'Feature', 'Point' and 'FeatureCollection' | Written in one place, and no code reads them: the loader reads only `GEOMETRY`'s `COORDINATES` and `PROPERTIES` |
| 6, round 1 | `test_a_state_without_its_area_file_fails` reads every source file of the places for none of them | A few seconds: the places' files are national, so any state's read reads them all |
| 6, round 2 | `vaccination_sites/load.py` reads a pharmacy's state by its address's `STATE_CODE` and deletes by its county's state | Check 5 holds them to be the same, 0 of 56,056 differ, and the wiki says so |
| 6, round 2 | No test holds that a pharmacy load with codes keeps the other states' sites | Only tests pass codes, and the shared `in_states()` filter has that test in the places' loader. Round 3's test of the load may cover it |
| 5, round 6 | c6a604c and e86ef0c each hold three changes | Committed and pushed; a rewrite of the branch's history isn't the run's |

## Checks that fail on purpose

Check 6 in 38 states, check 3 in Mississippi and Montana, and check 10 in AK, CA, ID, NV, OR, SD, UT and WY: see
"Waiting for a later phase". `data.state_checks`
exits with 1 while they fail.

## Limits used

| Source | Used | At most | Left |
| --- | --- | --- | --- |
| OpenStreetMap's search | 2,711 searches | 3,000 | 289 |
| The web, for corrections by hand | 91 by the run's count; the reports name 87 (81 in phase 3, round 1, and 6 in round 4) | 100 | 9 |
| The registry's lookup service | None | 50 | 50 |
| Overpass, pharmacies | All 51 states from the first server, none without | 4 tries on each server, for each state | |
| Overpass, community centers | 42 states; AL, ME, MS, MT, NH, SD, UT, WI and WY used their 8 tries and went without | 4 tries on each server, for each state | none for those 9 |
