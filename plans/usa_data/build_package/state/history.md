# History

How the build went, one row per round, oldest first. The run adds a row when a round's report is written. The
details are in `reports.md`, the changes in git.

| Phase | Round | Turns | Date | What it did | What the further review found, and what came next | Last commit |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 1 | 1 | 2026-12-19 | The worktree, the tools, the tracker, the run's database, today's numbers and the sources | Round 2, as the phase asks | none |
| 0 | 2 | 2 | 2026-12-19 | The setup again from nothing but the tools, and an independent look at safety | Nothing important. Phase 0 done | none |
| 1 | 1 | 3 | 2026-12-19 | The 50 area files, the states that are on (only NY), the loader, check 1 and its tests | Round 2, as the phase asks | 3e32d1f |
| 1 | 2 | 4 | 2026-12-19 | Broken on purpose and caught; S4; four faults in the run's tools fixed | Nothing important left. Phase 1 done | 3e32d1f |
| 2 | 1 | 5 | 2026-12-19 | The list of open pharmacies from the drug plans and the registry | Round 2, as the phase asks | 14ac6ca |
| 2 | 2 | 6 | 2026-12-19 | S4, and the build broken on purpose four ways | Two important ones kept with their reasons; round 3, as the phase asks | 8e6313c |
| 2 | 3 | 7 | 2026-12-19 | S5 worked out every number again; S4 again | Eight findings: round 4 | 8e6313c |
| 2 | 4 | 8 | 2026-12-19 | The eight fixed: shop names that tie or are empty, one function for the states | Nothing important. Phase 2 done | bc9d4bd |
| 3 | 1 | 9, 10 | 2026-12-19 | Coordinates from the Census, the supplier list and OpenStreetMap, the county, the corrections, the file, its checks | Round 2, as the phase asks | f7581fa |
| 3 | 2 | 11 | 2026-12-19 | S4, and the phase broken on purpose four ways | Four important: round 3 | f7581fa |
| 3 | 3 | 12 | 2026-12-19 | The county and the search's answer only where they belong; S5 on 200 positions | Two important: round 4 | 0eff5d9 |
| 3 | 4 | 13 | 2026-12-19 | Five exact Census matches looked up by hand | Three important: round 5 | f89f344 |
| 3 | 5 | 14 | 2026-12-19 | Overpass's tries kept across runs, directions with a stop, Eckerd in check 7 | Two important: round 6 | 0e234e2 |
| 3 | 6 | 15 | 2026-12-19 | The supplier list matched by the first word after the number, as T3.2 says | One important, after the last round allowed: the run stopped | a9637a9 |
| 3 | stop | 16 to 26 | 2026-12-20 | The goal started again unchanged, so it stopped again; then short answers to the goal's checker | The owner allowed a seventh round | a9637a9 |
| 3 | 7 | 27 | 2026-12-20 | `same_street()` reads "S" as "South"; this folder made | Nothing important. Phase 3 done | 885c1c0 |
| state | | 28 | 2026-12-20 | The state folder made ready for a new session, from research and a reference repo (D3): this history, the lessons, a read order, a status line, and a check at a session's start | Next: phase 4, round 1, in a new session | cca8c67 |
| state | | 29 | 2026-12-20 | A dry run of a new session by a fresh reviewer, and what it found fixed: a wrong lesson about `tmp/tools`, the order of a turn's end, the tracker's rules, the wiki step | Next: phase 4, round 1, in a new session | 0478391 |
| 4 | 1 | 30 | 2026-12-20 | The loader reads the built file of every state, sites and bases near a county's areas too, the docs and the data page, New York against phase 0 | Round 2, as the phase asks | 000c5a6 |
| 4 | 2 | 31 | 2026-12-20 | Broken on purpose: a row with one coordinate, a county the Census lacks, a site at 100 km; a test now holds a site to the limit; S4 | S4: one important, the loader's tests read the whole country; round 3 | c46c1ac |
| 4 | 3 | 32 | 2026-12-20 | The loader's tests on the five test states, the wording fixed; S5 on 10 counties, ny_changes.md against the file, S4 again | Nothing important. Four minor findings fixed in round 4 | cc7075f |
| 4 | 4 | 33 | 2026-12-20 | The row far from its county placed among another county's areas, tribal pharmacies on the data page, the wiki on what the tests read; S4 again | Nothing important by the workflow's definition: the other tests' speed is phase 6's T6.2. Phase 4 done | d418af6 |
| 5 | 1 | 34 | 2026-12-20 | The national places: downloads, the build step with Overpass for 51 states, the loader, checks 8 to 10, tests, docs and the page | C5.1, C5.2 and C5.4 fail, each with its reason found; round 2 | ebad974 |
| 5 | 2 | 35 | 2026-12-20 | The four breaks, handled; S3, S1 and S2 again; S4 on the whole phase; no fix for C5.1, C5.2, C5.4 within the rules | S4: five important, among them two weak tests, a lost guard and two DRY breaks; round 3 | ebad974 |
| 5 | 3 | 36 | 2026-12-20 | Round 2's findings fixed: the nearest area in the place's own state, the town halls by name, stronger tests, shared code; S5 agrees in every state | S4: a crash when a place names a county of a state not read; round 4 | 0502e89 |
| 5 | 4 | 37 | 2026-12-20 | A place naming another state's county refused first, the crash gone; the build step's writing shared; S4 again | S4: C5.1 important, with no fix within the rules; minor ones for round 5 | 82bf662 |
| 5 | 5 | 38 | 2026-12-20 | The library survey as Windows-1252, a load of some states touching only theirs, a regression that S1 found corrected | S4: C5.1 important again, no fix within the rules; round 6, the last | c81d4ab |
| 5 | 6 | 39 | 2026-12-20 | The built files read in their one encoding, check 10's sentence written out in its test, a college office and a closed one; S1, S3, S6 and S4 again | S4: C5.1 important again, with no fix within the rules, after the last round allowed: the run stopped | 02b572f |
| 5 | 7 | 40 | 2026-12-20 | The goal started again with D4; C5.1 and C5.2 measured again and passed with their reasons; the README on asking a state again; S4 told of D4 | S4: two important, the source's county kept only within 100 km, and check 10's sentence typed in its test; round 8 | cec3e9a |
| 5 | 8 | 41 | 2026-12-20 | The source's county kept however far, as T5.3 says; checks 9 and 10's sentences and Overpass's keys named; C5.3 to C5.5 again, S1, S2, S3, S6 and S4 | S4: nothing important; C5.4 passes by D4 with its reason. Phase 5 done | 21a6181 |
| 6 | 1 | 42 | 2026-12-20 | The county index from load_docs(); the pharmacy loader takes codes, and every test reads TEST_STATES only; the whole country loaded, measured and put back; the cache measured | C6.1 to C6.7 pass; S1 273 seconds; round 2 | 67cea71 |
| 6 | 2, begun | 43 | 2026-12-20 | S1 started, then stopped at the owner's word (D5) before its result | Round 2 goes on in a new session | 542bbe9 |
| 6 | 2 | 44 | 2026-12-20 | A new session; S1 first failed on an owned site left in the test database by turn 43's stopped run, found and gone; S1 266 seconds, C6.6, S2, S6 and S4 | S4: no behavior untested; the filter's dict test and this computer's measurements in the wiki, important by the rules; round 3 | 7fb6cc0 |
| 6 | 3 | 45 | 2026-12-20 | The filter's dict test replaced by a test of a pharmacy load with and without codes, proved by two breaks; the wiki without this computer's measurements, and on what the tests pair; S1 276 seconds, C6.6, S2, S6 and S4 | S4: nothing important, six minor with reasons. Phase 6 done | 58a105b |
| 7 | 1 | 46 | 2026-12-20 | CT and WV on in the run's database: CT passed as built; WV's check 6 and the map's look fixed by 9 corrections from OpenStreetMap and the Census; both campaigns, the speed, back to NY; S1 | Nothing important; round 2, as the phase asks | d94cdfc |
| 7 | 2 | 47 | 2026-12-20 | C7.1, C7.3 and C7.7 again; S5 on the lowest and highest counties from the files; S2 and S6 at the phase's end | S5 agrees to 0.00 points; five sentences corrected to what the files show. Phase 7 done | 734aedc |
| 8 | 1 | 48 | 2026-12-20 | S3 for all 51; 153 corrections by OpenStreetMap, the ZIP code and the address; 102 plans with every state on; states.md's section "Checked on 2026-12-20" and its groups; back to NY; S1 | 30 states pass every check where 10 did; C8.3 by D4 with its reason; round 2 | 899abae |
| 8 | 2 | 49 | 2026-12-20 | S5 on CO, CT, LA, NY, PA; S4 on every one of the 153 corrections; C8.1 and C8.2 again | S5 agrees, one difference with its reason; S4: four corrections wrong, the ZIP code rule unsound as stated, checks 4 and 8 misstated in states.md, rollout.md's groups behind; round 3 | 5a89ec8 |
| 8 | 3 | 50 | 2026-12-21 | Six ZIP code rows and Laurelville taken back, Millville's CVS in its Target, the why of each the page its position comes from; checks 4 and 8 in states.md and rollout.md's groups; plans, C8.2, S1, S2, S6 again | S4: round 2's findings fixed; Kalispell and Marlton out wrongly, check 8 against the named ones not stated as a departure, "Ready" leaves out checks 11 and 13; round 4 | 99c5994 |
| 8 | 4 | 51 | 2026-12-21 | Kalispell and Marlton to the supplier list's point; one rule for checks outside their number, by D4, in states.md's rows and groups and in rollout.md; Texas's check 4 as 94.2%; plans, C8.2, S1, S2, S6 again | S4: the rule followed in all 51 rows, but DC's and MN's check 8 rests on old Overpass answers, data missing; round 5 | e22e166 |
| 8 | 5 | 52 | 2026-12-21 | Check 8 failed in DC and MN by the dates of their Overpass answers; "Ready" and the groups A 24, B 9, C 8, D 7; the store page; C8.1, S6 and S4 again | S4: nothing important; five minor ones in the plan's documents left for phase 9. Phase 8 done | 49f7a89 |
| 9 | 1 | 53 | 2026-12-21 | README.md, ARCHITECTURE.md, geospatial_design.md, the pharmacy README, the plan's status and rollout.md's ticks; the rows that waited for phase 9; T9.6's search, links, numbers, S1, S2, S6 | Nothing important; round 2, as the phase asks | dbfe70f |
| 9 | 2 | 54 | 2026-12-21 | S4 of the docs and their words; C9.1, C9.3 to C9.5 again | S4: 5 important (the build's start date, a sentence made false, the areas' loading, "181 by hand", the pilot's record only in tmp/), 17 minor; round 3 | c44fb17 |
