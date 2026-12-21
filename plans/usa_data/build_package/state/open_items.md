# Open items

**Status, 2026-12-20, after turn 40:** phases 0 to 4 are done, and phase 5's rounds 1 to 7. The owner's D4 lifts
the limits of checks: C5.1 and C5.2 pass with their reasons. Next is phase 5, round 8. Nothing runs, the run's
database is stopped with its files kept, and 40 of the 90 turns are used.

## Next

Phase 5, round 8: round 7's S4 findings.

- Important 1: `county_of()` keeps the source's county whenever the 2020 Census has it, as candidate_sites.md
  says, without the 100 km condition; the nearest area's county only for the rest and in Connecticut. Its test
  holds that rule. Some sites in Alaska, Utah and Nevada change county, so C5.3, C5.4 and C5.5 run again.
- Important 2: `test_checks_9_and_10_find_their_faults` builds check 10's sentence from `TOO_FAR` and `LOCATION`
  again, and check 9's "has none" gets a constant in `data/state_checks.py`.
- Minor 6, 7 and 8: the reports call check 10's lines sites, not schools; Overpass's answer keys named in one place;
  the comment of `ENCODING` in `candidate_sites/build.py`.
- Then `load.sh` with every state on, S3, S1, S2 if the README or page changes, the wiki, and S4 again. C5.4 passes
  by D4 if its reason is found. The phase started at 54f02ed.

1. If it's a new session: "Start of a run" in the workflow, with `tests.sh candidate_sites vaccination_sites data`
   and `npm test` in `frontend/`. At the end of round 7: 55 passed in `candidate_sites`, 93 in `vaccination_sites`,
   117 in `data`, 1427 in all, and 578 in the frontend. S1 takes about 9 minutes, so the Bash tool moves it to the
   background: wait for its notice, and start S4 only after S1 has passed.

## Important, still open

| Found in | What | For |
| --- | --- | --- |
| Phase 5, round 7 | `county_of()` keeps the source's county only when one of its areas is within 100 km, which T5.3 doesn't say: about 25 remote schools move to a neighbor county | Phase 5, round 8 |
| Phase 5, round 7 | `test_checks_9_and_10_find_their_faults` types check 10's sentence and "has none" | Phase 5, round 8 |
| Phase 5, rounds 1 to 7 | C5.4: 109 sites over 100 km from every area of their county, 103 in Alaska and 6 in Utah, before round 8's change of the county rule | Phase 5, round 8: measured again, and passes by D4 if its reason is found |

## Passed by D4, with their reasons

| Check | Measured | Reason |
| --- | --- | --- |
| C5.1 | 10,732 community centers with a name, against 12,200 to 15,000 | 9 states went without after their 8 tries of Overpass (AL, ME, MS, MT, NH, SD, UT, WI, WY); about 1 in 5 has no name, not 1 in 13, so all 51 would give about 11,600. MN's and DC's answers hold data from May and June 2026 |
| C5.2 | 477 schools in a detention center, against 607 | The plan's words match 477 names in the file, 484 anywhere on a line. The 9 states have no community centers, and DC and MN are 15% and 11% under states.md |

## Waiting for a later phase

| What | Found in | For | Why it waits |
| --- | --- | --- | --- |
| A look by hand at 3 counties that are new against the 185 of `states.md` without a pharmacy: Monroe (IA), Owsley (KY), Mineral (NV) | Phase 3, round 1 | Phase 8 | T3.9: the look by hand waits until the county's state is prepared |
| Check 6 fails in 38 states: 350 pharmacies over 5 km from the other source's position are still unsure | Phase 3 | Phase 8, which writes each state's failures into `states.md` | The phase caps the work by hand at 30 |
| Check 3 under 95%: Mississippi, 619 of 654; Montana, 221 of 234 | Phase 3, round 1 | Phase 8, as above | C3.5 allows up to 3 states. Rural addresses on numbered highways that neither the Census nor the search finds |
| Overpass's second server was down in phase 0 | Phase 0, round 1 | Phase 5, whose places come from Overpass | Phase 3 needed only the first server |
| S1 takes 713 seconds since phase 5, against 231 at the start (C0.4). Since phase 4, 304: `data/tests/test_loaders.py`, `access/tests/test_baseline.py`, `deployments/tests/conftest.py`, and the server's `test_access.py`, `test_deployments.py`, `test_sites.py` and `test_swagger.py` read the whole pharmacy file. `test_a_site_in_a_very_wide_county` takes Clark County's pharmacy from it: Nevada is among `TEST_STATES`; it also types 'NV' apart from `CLARK`, and runs for candidate sites too | Phase 4, rounds 1 and 3 | Phase 6, T6.2 and C6.2 | C6.2 allows a quarter more than C0.4. The loader's own tests read only `TEST_STATES` since round 3 |
| The tests of `deployments`, `routing` and the server still load the candidate sites of every state, about 154,000 against 7,240 before: `deployments/tests/conftest.py`, `deployments/tests/test_route.py`, `routing/tests/conftest.py`, `server/tests/test_deployments.py` | Phase 5, rounds 2 to 6 | Phase 6, T6.2 | Only `candidate_sites`' own tests read the states that are on. Also `test_a_state_without_its_area_file_fails` reads every source file only to skip it, and `data/tests/test_loaders.py` reads every state's places |
| `sources.md` calls the NCES files Latin-1; they're UTF-8 | Phase 5, round 6 | Phase 9 | The plan's slip; the code reads them right |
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
| 5, round 6 | c6a604c and e86ef0c each hold three changes | Committed and pushed; a rewrite of the branch's history isn't the run's |

## Checks that fail on purpose

Check 6 in 38 states, and check 3 in Mississippi and Montana: see "Waiting for a later phase". `data.state_checks`
exits with 1 while they fail.

## Limits used

| Source | Used | At most | Left |
| --- | --- | --- | --- |
| OpenStreetMap's search | 2,711 searches | 3,000 | 289 |
| The web, for corrections by hand | 91 by the run's count; the reports name 87 (81 in phase 3, round 1, and 6 in round 4) | 100 | 9 |
| The registry's lookup service | None | 50 | 50 |
| Overpass, pharmacies | All 51 states from the first server, none without | 4 tries on each server, for each state | |
| Overpass, community centers | 42 states; AL, ME, MS, MT, NH, SD, UT, WI and WY used their 8 tries and went without | 4 tries on each server, for each state | none for those 9 |
