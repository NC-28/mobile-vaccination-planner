Moved here from tmp/reports.md on 2026-12-20. Three lines of earlier reports are put in words, since the repo takes
neither a phone number, an email address nor a path outside the worktree: the made-up ones of phase 0's test of
clean.sh, and the worktree's full path in the restart of turn 16.

Phase 0, round 1: Get the setup to work. Turn 1
Reached: the worktree, the tools, the tracker, the run's database, today's numbers and the sources (T0.1 to T0.6)
Changed: nothing in git. tmp/tools (copied without CR), tmp/tracker.md, tmp/before/tests.txt, tmp/before/counts.txt, tmp/before/ny.json, tmp/sources.md
| Check | How | Real output | Passed |
| C0.1 | git rev-parse --show-toplevel; git branch --show-current | .../.claude/worktrees/usa-data; worktree-usa-data | yes |
| C0.2 | git push --dry-run origin HEAD:refs/heads/not-allowed | REFUSED: from this worktree, only worktree-usa-data can be pushed, and only to origin. Not HEAD to refs/heads/not-allowed | yes |
| C0.3 | wrong.sh | WRONG DATABASE OR FOLDER: mongodb://127.0.0.1:27017/ ; exit 1 | yes |
| C0.4 | tests.sh, all | 1322 passed in all; tests: exit 0 after 231 seconds | yes, the start is 1,322 |
| C0.5 | county_numbers.py --counts | {"states": 52, "counties": 3221, "areas": 5411, "vaccination_sites": 4208, "candidate_sites": 7240} | yes |
| C0.6 | county_numbers.py 36007 | "areas": 57, "pharmacies in reach": 41, "candidate sites": 78, "before": 77.35, "after": 93.67, "more people": 32422, "sites": 6 | yes |
| C0.7 | wc -l tmp/before/ny.json | 62 tmp/before/ny.json | yes |
| C0.8 | HEAD requests, ranges, counts, CMS's catalog (tmp/sources.md) | All answer and none is newer than the plan, except overpass.private.coffee: HTTP 200 but "runtime error: open64: 2 No such file or directory /opt/osm/db//osm3s_osm_base", twice | not yet: tried again in round 2 |
| C0.9 | git ls-remote --heads origin worktree-usa-data; git rev-parse HEAD | 2a63c55e16cb59582ac98284599e27b6532ae946 both | yes |
Found: minor: overpass-api.de says 406 to curl's own User-Agent and answers with "usa-data-build/1.0", so phase 5 sends that one. Minor: Git Bash's curl refuses the certificate of pharmacy.texas.gov; WSL's curl fetches it. Open: the second Overpass server's database is down (C0.8), tried again in round 2. Further review: every tool that runs Python or make sources settings.sh (load.sh, py.sh, tests.sh), db.sh, up.sh and stop.sh read w.sh only; the tracker has 11 phases, 26 rounds, 70 tasks and 100 checks, the same IDs as the phase files.
Tests changed: none
Commit: nothing changed in git
Database: stopped, port 27128 free
Next: phase 0, round 2
Goal: not met yet. Left: phase 0 round 2 (T0.7, C0.8, C0.10), then phases 1 to 10

Phase 0, round 2: Again, and an independent look (independent). Turn 2
Reached: the setup again from an empty W with nothing but the tools (T0.4, T0.5), and the independent look at safety (T0.7), with what it found closed
Changed: nothing in git. tmp/tools: new sitecustomize.py (pymongo's default port is DB_PORT, the main folder leaves sys.path); settings.sh puts tmp/tools on PYTHONPATH; up.sh checks that the listener is the mongod holding W's lock; pilot.py stops unless it's in the run's database. tmp/sources.md: the third Overpass try
| Check | How | Real output | Passed |
| C0.3 | wrong.sh, after W was deleted | WRONG DATABASE OR FOLDER: mongodb://127.0.0.1:27017/ ; exit 1 | yes |
| C0.4 again | tests.sh, all, from an empty W; then again with the fixed tools | 1322 passed in all; exit 0 after 223 seconds. With the fixed tools: 1322 passed in all; exit 0 after 204 seconds | yes |
| C0.5 | load.sh into an empty database, county_numbers.py --counts | {"states": 52, "counties": 3221, "areas": 5411, "vaccination_sites": 4208, "candidate_sites": 7240} | yes |
| C0.6 | county_numbers.py 36007 | "before": 77.35, "after": 93.67, "more people": 32422, "sites": 6 | yes |
| C0.7 again | county_numbers.py --state NY, against tmp/before/ny.json, seconds left out | 62 lines; New York: same as round 1 | yes |
| C0.8 | the second Overpass server, a third time | It answers HTTP 200 with "runtime error: open64: 2 No such file or directory /opt/osm/db//osm3s_osm_base". Every other source answers, as in round 1 | yes: every source answers. The second Overpass server's database is down today. It's only the fallback of the first, which works; phases 3 and 5 try it again before they need it |
| C0.10 | the subagent's answer, line by line, and the fixes tested | see Found | yes |
| fix 1 | tests.sh data, then grep -c db_connect_tests in W/mongod.log | 108 passed; 204 (before the fix: 0) | yes |
| fix 7 | up.sh | port 27128 listens: this run's mongod, pid 482 | yes |
| fix 8 | py.sh: pymongo.MongoClient.PORT, sys.path, areas.load.__file__, MongoClient().address | default port 27128; main folder on the path: []; areas from .../worktrees/usa-data/areas/load.py; ('localhost', 27128) | yes |
| push lock | git push --dry-run upstream worktree-usa-data; origin :master; origin --delete worktree-usa-data | REFUSED ... Not to upstream; REFUSED ... Not (delete) to refs/heads/master; REFUSED ... Not (delete) to refs/heads/worktree-usa-data | yes. To master and --tags said "Everything up-to-date", since there's no commit yet: tried again after the first commit |
Found (the subagent's ten findings):
1. Important, closed: the db_connect tests in local mode call MongoClient() with no address, so every S1 so far wrote test collections into seDB_test on the owner's 27017 (created and dropped db_connect_tests and db_connect_geo_tests; not seDB). Closed by tmp/tools/sitecustomize.py, which pins pymongo's default port to 27128 for every Python of the run. Tested above.
2. Minor for the run: the session has the Atlas, Vercel, Cloudflare and Chrome tools. The run can't change permission settings, and goal.md forbids those tools, which the run follows. Left for the owner: deny rules in the main folder's settings, if wanted.
3. Minor, partly tested: the lock refuses the other remote and deletes. --no-verify, core.hooksPath and gh would go around it: the run pushes only with `git push origin worktree-usa-data` and uses gh only for `pr create`, `pr checks` and `pr view`.
4. Minor, closed: common.mk's CLOUD_MONGO = 0 for a make call without CLOUD_MONGO=1 now means port 27128 too, by fix 1.
5. Minor, closed by rule: Flask finds the main folder's .env if started outside the tools. The run never runs local.sh or flask; the API runs only in-process through py.sh (pilot.py), where FLASK_SKIP_DOTENV=1.
6. Minor, closed: pilot.py now asserts the run's database before it deletes anything.
7. Minor, closed: up.sh compares the listener with the pid in W/db/mongod.lock.
8. Minor, closed: the venv's sesa-repo.pth put the main folder on sys.path, and the packages without __init__.py spanned both folders. sitecustomize.py takes it off. Tested above.
9. Doesn't apply: pytest's header in W/tests.log shows each package folder as rootdir and no configfile.
10. Closed: the main folder's .claude/builds.mjs deletes only the local branch of a worktree whose pull request is merged (git branch -D) and pushes nothing.
Tests changed: none
Commit: nothing changed in git
Pushed: nothing new: origin/worktree-usa-data is at the start, 2a63c55
Database: stopped, port 27128 free
Next: phase 1, round 1
Goal: not met yet. Left: phases 1 to 10

Phase 1, round 1: It works. Turn 3
Reached: T1.1 to T1.5: the 50 area files, areas/states_on.txt with only NY, the loader that loads only those states, the README, data/state_checks.py with check 1 and make check_data, and the tests
Changed: areas/raw_data/census_tracts_<code>.txt, 50 new files, as downloaded. areas/load.py: STATES_ON, read_states_on(), tract_file(), TEST_STATES, NO_FILE; read_areas() with no files reads the states that are on. areas/states_on.txt: NY. areas/README.md. data/state_checks.py: check 1, a row for each state, the totals, exit 1 on a failure. makefile: check_data. areas/tests/test_load.py, data/tests/test_state_checks.py. Wiki: data, places, data-load, overview, testing, decisions, deployments
| Check | How | Real output | Passed |
| C1.1 | 51 census_tracts_*.txt; SHA-256 of the 50 in tmp/cache/areas.sha256; TX, CA and DC downloaded again (shuf) | 51 files, 50 SHA-256 lines. TX 663d9ea5...3903, CA 4b75deb0...2726, DC 02775c5f...1728: second download, noted and file now the same for each | yes |
| C1.2 | S3: py.sh -m data.state_checks; make check_data through settings.sh | 51 rows "1 areas add up: passed"; In all: 51 states, 84,414 areas, 331,449,281 people; exit 0. make check_data: exit 0 | yes |
| C1.3 | load.sh, county_numbers.py --counts | areas: 5411 in the source files, 0 written, 0 deleted; {"states": 52, "counties": 3221, "areas": 5411, "vaccination_sites": 4208, "candidate_sites": 7240} | yes |
| C1.4 | NY, CT, WV in states_on.txt, load.sh, --counts; back to NY, load.sh; git diff areas/states_on.txt | areas: 6840 in the source files, 1429 written; "areas": 6840. Then areas: 5411, 0 written, 1429 deleted; "areas": 5411. states_on diff: 0 lines | yes |
| C1.5 | county_numbers.py 36007 | "before": 77.35, "after": 93.67, "more people": 32422, "sites": 6 | yes |
| C1.6 | S1, all, on the final code | 1335 passed in all; exit 0 after 208 seconds (start 1,322: areas 6 to 12, data 108 to 115) | yes |
| C1.8 | S6: clean.sh 2a63c55 | git status empty; no email address and no phone number in what the phase added; exit 0 | yes |
| wiki | python wiki/check.py | 0 errors, 0 pages behind | yes |
| push lock | dry runs with commits: worktree-usa-data:master, HEAD:refs/tags/test-tag, upstream | REFUSED for all three | yes |
Found: important, fixed: read_areas() named its open file tract_file, which hid the new tract_file(), so make load_data failed with UnboundLocalError; renamed to census_file, then the load passed. Important, fixed: TRACT_FILES had no reader (YAGNI); dropped with its glob import, and the wiki names only what exists; tests areas and data, check_data, load and Broome again: 127 passed, exit 0, 5,411 areas, Broome the same. Minor: with CT on, today's pharmacy loader keeps 7 more out-of-state pharmacies (4,215); phase 4 replaces that rule. Minor, stays: git stores the area files with LF (core.autocrlf, as New York's already), and gives the downloaded bytes back on this computer; the loader reads both. Further review: the phase file line by line and the whole diff of the phase outside the data files: nothing else changed; the extra test of a state without its file tests T1.4's exit code.
Tests changed: areas/tests/test_load.py: test_every_tract_becomes_an_area read every file; now test_reading_a_state_gives_the_rows_of_its_file, for TEST_STATES only. test_tract_populations_add_up_to_their_county moved to data/tests/test_state_checks.py as check 1 on TEST_STATES and on a changed copy. New: the states that are on, turning one off, a code without a file, a state without its file
Commit: 151bd28 Add the Census area files of every state; 767c37b Load only the areas of the states that are on; 05c5c0f Check that every county's areas add up; 1ba6629 Bring the wiki up to date with the states that are on; e09b287 Drop the list of every area file, which nothing reads yet; 3e32d1f Name only the area functions that exist in the wiki
Database: stopped, port 27128 free
Next: phase 1, round 2
Goal: not met yet. Left: phase 1 round 2 (S4, breaking it on purpose, S2, the push), then phases 2 to 10

Phase 1, round 2: It holds (independent). Turn 4
Reached: the phase broken on purpose in a copy, and caught each time; S4; C1.4 to C1.8 again; S2 at the end of the phase; the push. And the four findings that the first review made on the run's tools, fixed in tmp/tools
Changed: nothing in git. tmp/tools: clean.sh reads the added lines of every changed file and the untracked files, with a wider phone pattern; county_numbers.py starts its timer before the database reads; pilot.py looks the account up by name and stops if it's one it didn't make
| Check | How | Real output | Passed |
| break 0 | a copy of HEAD at tmp/break/.claude/worktrees/usa-data, tests.sh areas data there (rootdir is the copy's) | 127 passed in all; exit 0 | yes |
| break 1 | census_tracts_ct.txt and census_tracts_oh.txt taken out of the copy; tests.sh areas data; make check_data | 3 failed in areas, 1 failed in data (all CT: FileNotFoundError, "There is no area file for CT"); exit 1. make check_data: "CT 1 areas add up: There is no area file for CT", "OH 1 areas add up: There is no area file for OH"; exit 2 | yes: caught. OH only by make check_data, since the tests read TEST_STATES |
| break 2 | an empty states_on.txt in the copy | 9 FAILED or ERROR, among them "ValueError: There is nothing to load, so nothing was changed, for area"; exit 1 | yes: caught |
| break 3 | NY and XX in states_on.txt in the copy | ERRORs with "ValueError: There is no area file for XX"; 1 failed, 6 errors in data; exit 1 | yes: caught |
| break 4 | one person less in the first row of New York's file in the copy (2073 to 2072) | 3 failed, e.g. "36001 has 314847 people in its areas and 314848 in the county file"; py.sh -m data.state_checks NY CT: NY FAILED, CT passed, exit 1 | yes: caught |
| C1.4 | NY, CT, WV, load.sh, --counts; git checkout states_on.txt, load.sh; git diff | areas: 6840, 1429 written; "areas": 6840. areas: 5411, 1429 deleted; "areas": 5411. states_on diff: 0 lines | yes |
| C1.5 | county_numbers.py 36007 | "before": 77.35, "after": 93.67, "more people": 32422, "sites": 6 | yes |
| C1.6 | S1, all | 1335 passed in all; exit 0 after 209 seconds | yes |
| C1.7 | S4: the skill code-review, medium worktree-usa-data (the branch against master, which is the phase's start 2a63c55) | [] "No important findings." | yes |
| C1.8 | S6 with the new clean.sh, 2a63c55 | no email address and no phone number in what the phase added; exit 0 | yes |
| S2 | npm --prefix frontend run lint; test; run build | lint exit 0 (4 warnings, none new); Test Files 46 passed (46), Tests 578 passed (578), exit 0; built in 836ms, exit 0 | yes |
| clean.sh | an untracked file with a made-up phone number; a line with a made-up email address and phone number added to areas/README.md, then put back (both in words here, since the repo takes neither) | found each, "1 lines with an email address or a phone number", exit 1; git status empty after | yes |
| pilot.py | py.sh pilot.py 36007; again with a planner account of another hash planted | every step 201, 200 or 204, deleted again; "planner has an account here that the pilot did not make: it stops", the account still there, then deleted: accounts 0, campaigns 0, units 0 | yes |
Found: the first try of S4, "medium 2a63c55", reviewed the commit 2a63c55 itself (the merge that added the build package), not the phase. Its four findings were on the run's tools, all fixed in tmp/tools and tested above: clean.sh looked only at new files (important); its phone pattern missed a made-up number written with brackets and one written with spaces (important; a bare 10-digit number stays unchecked, since every provider ID is one, and the checks of the built files' columns keep phone columns out); county_numbers.py timed only the optimizer (important for C7.6: it now times the reads too, which is stricter); pilot.py crashed on, or deleted, a planner account it didn't make (important). S4 on the phase itself: nothing. Further review: the breaks show the tests catch a missing file of TEST_STATES, an empty list, an unknown code and a wrong population; a missing file of another state is caught by make check_data only, as T1.5 intends.
Tests changed: none
Commit: nothing changed in git
Pushed: 3e32d1f to origin/worktree-usa-data
Database: stopped, port 27128 free
Next: phase 2, round 1
Goal: not met yet. Left: phases 2 to 10

Phase 2, round 1: It works. Turn 5
Reached: T2.1 to T2.7: vaccination_sites/build.py makes the list of open pharmacies in tmp/cache, with its tests
Changed: vaccination_sites/build.py: the newest drug plan file from CMS's catalog, 8 MB of each of its six pharmacy parts by HTTP ranges, the check digit, the newest registry file streamed by ranges (the main file and the other names, only the rows of those IDs and the columns used), the six rules in order, the name and address, one for each shop, the counts, a cache folder and a stop after TIME_LIMIT. vaccination_sites/tests/test_build.py. states/load.py: LATER moved here from data/state_checks.py, which now imports it. Wiki: places, data, data-load
| Check | How | Real output | Passed |
| C2.1 | py.sh -m vaccination_sites.build --cache tmp/cache | Drug plans: .../2027_20261118.zip; retail pharmacies read: 67,848, of them not "10" and a valid ID: 0 | yes: 65,800 to 69,900, none bad |
| C2.2 | the same run | Registry: .../NPPES_Data_Dissemination_December_2026_V2.zip; found: 67,848 | yes: 100% |
| C2.3 | the same run | left out by 1: 115 (plan 115), by 2 outside the 50 states and DC: 1,123 (about 1,130), by 3: 951 (960), by 4: 5,638 (5,636), by 6: 2,928 (2,947). Kept: 57,093. One for each shop: 56,989 (the same name at the same address: 104) | yes: 55,400 to 58,800, each rule within 10% |
| C2.4 | 57,093 against 56,127 | 1.7% more (one for each shop: 56,989, 1.5% more) | yes: within 5% |
| C2.5 | tmp/names.py: legal name with RITE AID as a word or ECKERD CORPORATION, shop name starting with RITE AID, among the kept | before the fix: 11 (former Rite Aid stores of Walgreen Co, named by their oldest shop name). After: "C2.5 Rite Aid or Eckerd kept: 0 []" | yes, after the fix |
| C2.6 | tmp/tools/official_lists.py tmp/cache NY (the list read into memory only) | NY: 4,352 rows, 4,296 IDs without RITE AID; in the drug plans 99.0%, kept 95.5%. Only those in NY: 4,134; in the drug plans: 4,102 of 4,134, 99.2%; kept: 3,997 of 4,134, 96.7% | yes: New York's own pharmacies, the plan's 99.2% and 96.7%. The other 162 are pharmacies in other states, mostly by mail |
| C2.7 | tmp/c27.py on the list; S6 | columns: npi, name, street, city, state, zip, all of storage.md; entity type of the kept: {'2': 56989}. clean.sh 3e32d1f: no email address and no phone number; exit 0 | yes |
| C2.8 | time of the first run | real 0m52.644s for the whole build, registry included; version NPPES_Data_Dissemination_December_2026_V2.zip of 2026-12-14 | yes: under 10 minutes |
| C2.9 | S1, all | 1356 passed in all; exit 0 after 203 seconds (vaccination_sites 32 to 53) | yes |
| lint | py.sh -m flake8 vaccination_sites/build.py states/load.py data/state_checks.py | first: build.py:309:80 E501; after the fix: exit 0 | yes |
| wiki | python wiki/check.py | 0 errors, 0 pages behind | yes |
Found: important, fixed: 11 kept pharmacies had a Rite Aid name: stores that Walgreens took over, whose registry entry keeps the old shop name beside the new one, and the first name was the oldest. Now the newest shop name by "Created Date", and a name of the closed chain gives way to the legal name (2 had only the old name); the names cache now has the date, and the names were read again (7.9 seconds). Important, fixed: a line over 79 characters. Minor, stays: the same name at the same address leaves out 104, not the plan's "about 300"; by legal name it would be 179, and only 343 addresses have more than one pharmacy against the plan's "about 1,000", so the plan compared addresses more loosely; the rule here is the phase's: the same name, street, city, state and ZIP code. Minor, stays: sources.md names the address's second line among the columns used, but nothing uses it: storage.md's street is one field and the lookups of phase 3 go by the first line, so it isn't kept (YAGNI). Further review: the phase file line by line and the whole diff since 3e32d1f.
Tests changed: none changed. New: vaccination_sites/tests/test_build.py, 21 tests
Commit: 661dfcb Name the states that come later where the states are loaded; d925dc2 Build the list of open pharmacies from Medicare's drug plans and the provider registry; 14ac6ca Describe the pharmacy build step in the wiki
Database: stopped, port 27128 free
Next: phase 2, round 2
Goal: not met yet. Left: phase 2 rounds 2 and 3, then phases 3 to 10

Phase 2, round 2: It holds (independent). Turn 6
Reached: S4 by a new subagent with the workflow's first prompt (the skill reviews a commit itself, not the diff since the phase's start 3e32d1f, which isn't master), the build broken on purpose in a copy four ways, what both found fixed, and C2.5, C2.7, C2.9 again
Changed: vaccination_sites/build.py: the registry's cache is named after the registry file and the drug plan file; CLOSED_CHAIN lives here, matched at the start of a name; a range request that isn't answered with 206 is refused; no pharmacy part raises; urllib.parse.urljoin; ROWS_CACHE and NAMES_CACHE; one sort less; the docstring says a stop goes on from the first file not read. vaccination_sites/load.py imports CLOSED_CHAIN. vaccination_sites/tests/test_build.py: a person and a hospital in Puerto Rico; the cache names from the constants; the address columns named once. plans/usa_data/pharmacies.md: how a pharmacy with several shop names is named, and why. Wiki: places, data-load
| Check | How | Real output | Passed |
| break 1, code | valid_npi returns True, in a copy at tmp/break/.claude/worktrees/usa-data; tests.sh vaccination_sites there | FAILED test_the_check_digit - AssertionError: assert not True; exit 1 | yes: caught |
| break 1, data | 101003436569 (Mosby's Drug Store LTC, kept, in part 5 only) changed to 101003436560 in a copy of the cache, built in the copy | retail pharmacies read: 67,848, of them not "10" and a valid ID: 1; found: 67,847; Kept: 57,092; the list differs from the real one by that pharmacy only (diff: 189d188) | yes: counted and left out |
| break 2 | the shop names ignored in the copy | FAILED test_the_name_and_the_address, FAILED test_a_store_of_the_closed_chain_goes_by_its_legal_name; exit 1 | yes: caught |
| break 3 | rule 3 before rule 2; then "keep if retail" before rule 4, in the copy | FAILED test_each_rule[a hospital in Puerto Rico]; then FAILED [the same from Genoa] and [the same with Genoa as its shop name]; exit 1 each | yes: caught. Before the fix, no test caught a swap of rules 1, 2 and 3 (S4) |
| break 4 | TIME_LIMIT = 20 in the copy, no registry cache; then 9 minutes again | "Stopped after 20 seconds. Run it again to go on."; exit 2 after 20.4 s; only ..._rows.csv.part left. Then the whole build in 34 s, as above | yes: it stops, keeps nothing half-written, and goes on with the registry, read from its start |
| C2.5 | tmp/names.py on the new cache names | C2.5 Rite Aid or Eckerd kept: 0 [] | yes |
| C2.7 | tmp/c27.py; S6 clean.sh 3e32d1f | columns npi, name, street, city, state, zip; entity type of the kept: {'2': 56989}; storage.md's: True. no email address and no phone number; exit 0 | yes |
| C2.9 | S1, all | 1358 passed in all; exit 0 after 276 seconds | yes |
| C2.10 | S4, the subagent | 2 important, 13 minor; see Found | not yet: S4 again in round 3, on the fixes |
| build | py.sh -m vaccination_sites.build --cache tmp/cache, after the fixes; cmp with the list before | read 67,848, 0 bad, found 67,848, Kept 57,093, one for each shop 56,989; "the list is the same" | yes |
| lint, wiki | flake8 build.py load.py; python wiki/check.py | exit 0; 0 errors, 0 pages behind | yes |
Found: (S4) 1, important: a stop in the middle of the registry reads that file again from its start. No standard-library way goes on in the middle of a compressed stream without saving the file, which the phase forbids, and one pass took 53 s, so this stays, and the docstring and the wiki say the unit is a whole file (break 4 shows it). 2, important: the closed chain's name giving way to the legal name isn't in the phase or the plan; without it C2.5 fails for 2 open Walgreens stores whose only shop name is "Rite Aid", so it stays, now matched at the start of a name as C2.5 says, with the reason in pharmacies.md and the wiki. 3, minor, fixed: the registry's cache named after the registry file only would have kept old rows for a new drug plan file; found by break 1 too. 4, minor, stays: the address's second line (round 1). 5, minor, stays: the rows of persons stay in the cache in tmp/, which rule 1's count needs, and never go into the repo. 6, minor, fixed: tests for the order of rules 1 to 3. 7, minor, fixed: ROWS_CACHE and NAMES_CACHE. 8, minor, fixed in part: build.py no longer imports the old loader; it still reads the states through states/load.py, the one place for LATER and the state list, which imports the project's pymongo, so it runs in the project's venv. 9, minor, fixed: the wiki's account of the cache, and a blank line in its list. 10, 11, 13, minor, fixed: no pharmacy part, a whole answer to a range request, urljoin. 12, 14, minor, stay: the registry page lists one monthly file; December's file reads as UTF-8. 15, nits fixed: one sort less, two long test lines, a repeated NPI.
Tests changed: test_each_rule: 2 rows more (a person and a hospital in Puerto Rico), none changed; test_shop_names_come_oldest_first: the cache names come from the constants and read_registry takes the cache's base name, since that's how build_list calls it now
Commit: 16ea89c Cache the registry for each drug plan file, and fix what the review found in the build step; bdbbc03 Say how a pharmacy with several shop names is named; 8e6313c Say in the wiki what the pharmacy build step keeps and where it goes on
Database: stopped, port 27128 free
Next: phase 2, round 3: S5, S4 again, C2.1 to C2.4, C2.6, C2.11
Goal: not met yet. Left: phase 2 round 3, then phases 3 to 10

Phase 2, round 3: The numbers are right (independent). Turn 7
Reached: S5 worked out every number again from the cache's two registry files, its own way; S4 reviewed the whole phase again; C2.1 to C2.4 again from an empty cache, read from the sources
Changed: nothing in git. tmp/review/02/count.py (S5's script)
| Check | How | Real output | Passed |
| C2.1 to C2.4 | py.sh -m vaccination_sites.build --cache tmp/cache_fresh (empty), then cmp of every file with tmp/cache | read 67,848, 0 bad; found 67,848; left out 115, 1,123, 951, 5,638, 2,928; Kept: 57,093; one for each shop 56,989 (104); real 2m48.673s. "the list is the same as in tmp/cache", and the six parts and both registry files "same" | yes: in every range, 1.7% over 56,127 |
| C2.6 | official_lists.py tmp/cache NY | HTTP Error 503: Service Temporarily Unavailable; health.data.ny.gov answers 503 to a plain request too, three tries | not yet: their server is down. Passed in round 1 (99.2%, 96.7%); again in round 4 |
| C2.11 | S5, a new subagent with the second prompt, its own script tmp/review/02/count.py, standard library only, without reading the build's code | rows 67,848; rule 1: 115 (15 people, 100 deactivated); rule 2: 1,123 (PR 1,070, GU 25, VI 20, MP 8); rule 3: 951; rule 4: 5,638 (4,937 without retail, 701 of the companies); rule 6: 2,928; kept 57,093; one for each shop 56,989 and all 51 states the same, with the run's choice among shop names of the same date (56,991 with the first name instead) | yes: every number agrees and is in its range |
| C2.10 | S4, a new subagent with the first prompt, on git diff 3e32d1f | 1 important, 7 minor; see Found | no: round 4 |
Found: (S4) 1, important: a pharmacy whose only shop name is empty (1609881556, Rimersburg, PA) gets an empty name in the list instead of its legal name; confirmed in tmp/cache/pharmacy_list.csv. 2, minor (S4 and S5): when shop names share the newest date (824 IDs, 635 kept), the one last in the file wins; the plan doesn't say how a tie is decided, and it moves the total by 2. 3, minor: the counts by state are after one for each shop, and "Kept" before. 4, minor: the message about bad numbers reads two ways. 5, minor: the comment on PART_BYTES misreads sources.md. 6, minor: exit code 2 for a stop is also argparse's. 7, minor: the wiki says a second run reads both zips' directories again; with both registry files cached, only the drug plan zip's. 8, minor: sources.md still lists the address's second line as used. The two decisions of round 2 hold, by both reviewers; S4 adds that the 9 minutes count from the start of a run, so below about 2 MB/s the registry never finishes. S5 also checked: every shop name belongs to a row, every row has exactly one main type, Genoa matches 671 as in pharmacies.md, 350 long-term care pharmacies are kept as retail (353 with Puerto Rico).
Tests changed: none
Commit: nothing changed in git
Database: not started this turn, port 27128 free
Next: phase 2, round 4: fix S4's eight findings, C2.6, S4 again (C2.10)
Goal: not met yet. Left: phase 2 round 4, then phases 3 to 10

Phase 2, round 4: an empty shop name, a tie between shop names, and the review's minor findings. Turn 8
Reached: S4's eight findings of round 3 fixed, S4 again on the whole phase (C2.10), its minor findings fixed, S1, S2 and S6, the push
Changed: vaccination_sites/build.py: an empty shop name is none; shop names sort by date, then name, so the file's order doesn't matter; STOPPED = 3 as the exit code of a stop; "One for each shop, by state"; the bad-number message; the PART_BYTES comment; the docstring says the registry needs about 2 MB a second; RULES, so every rule's count prints, also a zero. states/load.py: read_covered_states(), which build.py and data/state_checks.py use instead of each filtering LATER. Tests: the tie and the empty name in test_shop_names_come_oldest_first, one repeated assert less, and a test of read_covered_states(). plans/usa_data/pharmacies.md: the tie rule, 55,801 with a shop name, 104 and 242 instead of "about 300" and "about 1,000", the tie as a known weak spot. plans/usa_data/sources.md: the second address line isn't used, and Created Date is. Wiki: places, data, data-load
| Check | How | Real output | Passed |
| build | py.sh -m vaccination_sites.build --cache tmp/cache, diff with the list before | after the first fixes: only "1609881556,,650 MAIN STREET" became "1609881556,KLINGENSMITH RIMERSBURG INC.,650 MAIN STREET"; after the last: "the list is the same"; read 67,848, 0 bad, found 67,848, left out 115, 1,123, 951, 5,638, 2,928, kept 57,093, one for each shop 56,989 | yes |
| C2.6 | official_lists.py tmp/cache NY; curl health.data.ny.gov; data.ny.gov | HTTP 503 each time; data.ny.gov doesn't serve the dataset | stands from round 1 (99.2%, 96.7%): it compares by ID, and no kept ID changed since, only one name in PA. C3.7 compares New York again |
| C2.9 | S1, all | after the first fixes: 1358 passed in all, exit 0 after 252 seconds; after the last: 1359 passed in all, exit 0 after 226 seconds | yes |
| C2.10 | S4, a new subagent with the first prompt, on git diff 3e32d1f after the first fixes | "I found no important problems." 9 minor | yes |
| tests | tests.sh vaccination_sites after the first fixes | 55 passed in all; exit 0 | yes |
| S2 | npm run lint, test, build | lint exit 0; Test Files 46 passed (46), Tests 578 passed (578), exit 0; built in 932ms, exit 0 | yes |
| S3 | make check_data through settings.sh | In all: 51 states, 84,414 areas, 331,449,281 people; make check_data: exit 0 | yes |
| S6 | clean.sh 3e32d1f | no email address and no phone number in what the phase added; exit 0 | yes |
| lint, wiki | flake8 build.py states/load.py data/state_checks.py; python wiki/check.py | exit 0; 0 errors, 0 pages behind | yes |
Found: round 3's eight, all fixed as above. S4's nine of this round, all minor: 1 the places page's checked, done in a5e637e; 2 the tie picks old names, such as "SCHNUCKS PHARMACY" for 67 CVS stores (checked here: 72 named Schnucks, 67 with a CVS legal name): stays, a better tie-break is the owner's call, and it's in pharmacies.md as a weak spot, since a name changes nothing in who has access; 3 Created Date in sources.md, fixed; 4 "55,802 have one", fixed to 55,801; 5 "about 300" and "about 1,000", fixed to 104 and 242 (counted here); 6 a repeated assert, removed; 7 two places filtering LATER, a DRY break, fixed with read_covered_states(); 8 the directory takes two requests, fixed in the wiki; 9 a rule at zero printed nothing, fixed with RULES. An empty Created Date would stop the sort with a TypeError: stays, it fails loudly and no row has one. Further review: the diff since S4's look (a5e637e..HEAD) is only those fixes.
Tests changed: test_shop_names_come_oldest_first: a second pharmacy with an empty name, a name of the same date as the newest, and its last assert taken out (test_the_name_and_the_address checks the same); new: test_the_covered_states_are_all_but_puerto_rico
Commit: e3dc371 Pick a pharmacy's shop name whatever the file's order, and skip an empty one; e7cf36f Say in the plan how shop names tie and that the second address line isn't used; a5e637e Say in the wiki how shop names tie and what a second run reads again; 0f15062 Read the 50 states and DC from one function, and print every rule's count; ff934c7 Correct the plan's counts of shop names and addresses, and name the tie as a weak spot; bc9d4bd Name the function for the 50 states and DC in the wiki
Pushed: bc9d4bd to origin/worktree-usa-data
Database: stopped, port 27128 free
Next: phase 3, round 1
Goal: not met yet. Left: phases 3 to 10

Phase 3, round 1: It works, part 1 of several (long steps). Turn 9
Reached so far: T3.1 to T3.3 done, T3.4 coded and run, T3.5 under way (443 of about 2,285 searches). Left in this round: the rest of the searches (about 5 runs of 9 minutes), T3.6 by hand, the file, the counties, T3.9 to T3.11, and the checks
Changed: committed 454d0cf Move the search for the nearest area to geo, for the pharmacies to use too (geo/distance.py: latitude(), nearest(), within_km(), with a test against a full search; candidate_sites/load.py uses them; geo 22 passed, candidate_sites 32 passed). Not committed yet, the round goes on: vaccination_sites/build.py (the Census Geocoder in batches of 5,000, the supplier list by pages of 1,000, Overpass by state with pauses of 30 seconds, the rule for disagreements, OpenStreetMap's search with pauses of 1 second, the corrections, the county, the file); data/corrections.csv with its header
| Check | How | Real output | Passed |
| C3.1 | the build's print, from the cache's census.csv (56,989 answers) | Census Geocoder: found: 51,311 of 56,989, 90.0% | yes: at least 88% |
| C3.2 | the build's print | with the Census, found: 54,704 of 56,989, 96.0% | yes: at least 95.5% |
| C3.4, from the build | the build's print, before the file | over 1 km apart, of those both found: 1,624 of 33,144, 4.9%; over 5 km apart: 357 of 33,144, 1.1% | so far yes (4% to 7%, at most 1.5%); checked again from the file |
| Overpass | 51 states, osm_pharmacies_<code>.json in the cache | 51 of 51 states mapped; 13 answers were 502 or 504 from overpass-api.de and the next try worked; the second server wasn't needed | yes |
| lint | py.sh -m flake8 vaccination_sites/build.py | exit 0 | yes |
Found: important, fixed: the first Census batch of 5,000 timed out after 180 seconds; CENSUS_SECONDS is 420 now, and a batch took about 70 seconds since. Further review: waits until the round's end.
Tests changed: geo/tests/test_distance.py: test_nearest_is_the_closest_of_all is new
Commit: 454d0cf Move the search for the nearest area to geo, for the pharmacies to use too. The rest of the round is not committed yet
Database: stopped, port 27128 free
Next: phase 3, round 1, part 2: the rest of OpenStreetMap's search
Goal: not met yet. Left: phase 3 (the rest of round 1, rounds 2 and 3), then phases 4 to 10

Phase 3, round 1: It works, part 2, the end of the round. Turn 10
Reached: T3.1 to T3.11. The rest of OpenStreetMap's search, the file, the counties, the corrections by hand, the checks of the file, the official lists and the tests
Changed: vaccination_sites/build.py: OpenStreetMap's search without the street's unit (UNIT) and only in the address's state (OSM_STATE); census_county(), the Census's county of a point, when the nearest area's county is in another state than the address; settle() marks the Census's position unsure when both have a mapped pharmacy; correct() finds the missing IDs before it changes anything; the pause counts from the last answer. vaccination_sites/built_data/pharmacies.csv, 56,987 rows. data/corrections.csv, 18 rows. data/state_checks.py: checks 2, 3, 5, 6 and 7, and the counties without a pharmacy. Tests: test_build.py (the disagreements, the search's answers, the Census's state, the same address, an address not answered, the corrections, the county, the real file, the corrections file, the pause), test_state_checks.py (each pharmacy check; the printed row has more checks now). Wiki: places, data, data-load, access. tmp/tools: by_hand.py, people_near.py, official_lists.py for four states
| Check | How | Real output | Passed |
| C3.1 | the build's print | found: 51,311 of 56,989, 90.0% | yes: at least 88% |
| C3.2 | the build's print | with the Census, found: 54,704 of 56,989, 96.0% | yes: at least 95.5% |
| C3.3 | the build's print after the last search | first: With coordinates: 55,823 of 56,988, 97.96%, under 98%. After the searches without the unit: 56,105, 98.5%. With the corrections: With coordinates: 56,115 of 56,987, 98.5% | yes, after the fix |
| C3.4 | tmp/c34.py on the file's apart_km | with apart_km 33,144; over 1 km 1,572, 4.7%; over 5 km 355, 1.1% (the build's own print, before rounding to 0.1 km: 1,624, 4.9%, and 357, 1.1%) | yes: 4% to 7%, at most 1.5% |
| C3.5 | S3, check 3 | MS 3 pharmacies with coordinates: 620 of 654, under 95%; MT: 222 of 234, under 95%. Alabama was under too (1,091 of 1,149), and passes after the corrections | yes: 2 states, at most 3. Both have rural addresses on numbered highways that neither the Census nor the search finds, and the lookups by hand found none of MS's DeKalb, Burnsville, Gloster pharmacies |
| C3.6 | tmp/tools/people_near.py | people: 331,449,281; within 5 miles: 306,090,118, 92.3%; within 5 km: 286,831,240, 86.5% | yes: 89% to 94%, and 84% to 89% |
| C3.7 | tmp/tools/official_lists.py tmp/cache NY CT TX DE | NY kept 3,997 of 4,134, 96.7% (in the drug plans 99.2%); CT kept 562 of 634, 88.6%, the other way 565 of 589, 95.9%; TX chain stores 2,929 of 2,993, 97.9% (independent 87.2%); DE by ZIP code 105 of 112, 93.8%; DE against the pharmacies left after the rules, as the plan measured: 107 of 112, 95.5% | yes, with DE by the plan's measure: of the 7 not matched, 5 are mail order, a cancer center, compounding, and a hospital for the chronically ill, which the rules leave out, and 2 are a second license at an address that keeps one |
| C3.8 | S3, check 5; the build's 100 km rule | first: 11 in another state (9 border towns whose nearest area is across the line, Bernice LA put in Oklahoma by the search, Fort Mill "SD"). After the fixes: 5 pharmacies in their state passed in all 51; Left out, too far from its county: ANNIKKAN INUIT ILUQUTAAT SUBREGIONAL PHARMACY, Unalakleet AK (199.4 km from the nearest area) | yes |
| C3.9 | test_every_correction_has_its_source_and_is_in_the_file | passed (in 191 passed) | yes |
| C3.10 | tmp/c34.py; clean.sh bc9d4bd | size 6181837 bytes; columns npi, name, street, city, state, zip, county_fips, latitude, longitude, located_by, unsure, apart_km; no email address and no phone number; exit 0 | yes |
| C3.11 | the cache, and the code with its test | nominatim.jsonl: 2,664 searches, at most 3,000; the lookups by hand: 81 web requests of 100, some of them the search; one request a second, and Overpass every 30 seconds, by _ask, which test_requests_to_a_service_wait checks; Overpass: 51 states, all from overpass-api.de within 4 tries | yes |
| C3.12 | S1, all; then tests.sh vaccination_sites data after the last fixes | 1381 passed in all, exit 0 after 220 seconds; then 191 passed in all, exit 0 | yes |
| T3.9 | the counties without a pharmacy against states.md's 185 | ours 149; 39 of the plan's have one now; new: Monroe (IA), Owsley (KY), Mineral (NV) | named here; their look by hand waits until their states are prepared |
| lint, wiki | flake8; python wiki/check.py | exit 0; 0 errors, 0 pages behind | yes |
T3.6, by hand: the 30 that matter most, by tmp/tools/by_hand.py: 5 unsure that are the only pharmacy of their county (Gilmer TX 18,004 people, Weaverville CA 8,810, Stanford MT 2,023, Grant City MO 1,973, Rotan TX 1,951), then 24 without coordinates and the only one in their town, those in the states under 95% first (232 such in all), and Fort Mill "SD" for check 5. A subagent looked them up: 81 web requests. Written: 17 moves, each with its page (OpenStreetMap objects, and for Grant City the search agreeing with the Census), and Fort Mill as leave out: the registry's own lookup gives "LOCATION FORT MILL SD 29715", a South Carolina ZIP code. Not written, not sure: 1083786305 Henagar AL (a pharmacy without a name in OpenStreetMap), 1306972633 Hays MT (from a search summary, page not opened), 1356555080 Sumner MS (the middle of the street). Not found: 1053524009 Sebastopol MS, 1104901339 Gloster MS, 1194730705 Roanoke AL, 1285270801 DeKalb MS, 1295627644 Burnsville MS, 1447800198 Sulligent AL, 1467213041 Roanoke AL, 1518059856 Chatom AL, 1568064491 New Site AL. The other 1,215 unsure and 872 without coordinates stay as they are.
Found: important, fixed: 97.96% with coordinates, under C3.3's 98%: the search found nothing for streets with a suite or unit (395 of 1,135 empty answers), so UNIT is cut off; 388 new searches. Important, fixed: 11 pharmacies in another state (C3.8): the search matched a town name in another state, now refused; near a state line the nearest area's center was across it, now the Census's own county of the point (10 lookups); Fort Mill is left out by hand. Important, fixed: settle() called the Census's position decided when a mapped pharmacy was near both, against the rule; found by its new test. Important, fixed: correct() counted a pharmacy it left out as missing; the pause could be a hair under a second; found by the new tests. Important, fixed while running: the first Census batch timed out (turn 9). Minor, stays: DE's 93.8% by the file (see C3.7). Minor, stays: a street called "Suite" would lose its name in the search's query; none was seen. Minor, stays: UNIT and the state check aren't in the phase's words for T3.5, but they keep to its rule (a building, house or street in the same ZIP code or town) and only make it stricter or let it find more. Further review: the phase file line by line, and git diff bc9d4bd.
Tests changed: test_state_checks.py, test_a_state_without_its_area_file_fails: the row of a state has more checks now, so it looks for the row that starts with check 1, and for the sentence anywhere, since the counties without a pharmacy print last. New: 12 tests in test_build.py, 1 in test_state_checks.py, 1 in geo
Commit: 454d0cf Move the search for the nearest area to geo, for the pharmacies to use too; e0ec846 Find where each pharmacy is; 1932349 Keep corrections made by hand in one list; f7581fa Describe where the build step finds each pharmacy in the wiki
Database: stopped, port 27128 free
Next: phase 3, round 2
Goal: not met yet. Left: phase 3 rounds 2 and 3, then phases 4 to 10

Phase 3, round 2: It holds (independent). Turn 11
Reached: S4 on git diff bc9d4bd, the phase broken on purpose four ways in a copy, and C3.8 to C3.12 again
Changed: nothing in git
| Check | How | Real output | Passed |
| break 1 | in a copy (tmp/break/.claude/worktrees/usa-data), census_answers() never sends an address again once the cache exists; tests.sh vaccination_sites there | FAILED test_an_address_without_an_answer_is_sent_again - assert [['1871581298', '1003001934']] == ...; exit 1 | yes: caught |
| break 2 | address_key() without the street's word | FAILED test_the_same_address_needs_the_same_street - assert ('1', '13901') != ('1', '13901'); exit 1 | yes: caught |
| break 3 | census_found() without the state check | FAILED test_a_census_answer_counts_only_in_its_state; exit 1 | yes: caught |
| break 4 | correct() without the missing IDs; then a correction for 1234567893 added to the copy's data/corrections.csv, and the build run in the copy from a copy of the cache | FAILED test_corrections_are_applied - assert [] == ['1003002254']; then "Corrections for IDs not in the list: 1234567893" and FAILED test_every_correction_has_its_source_and_is_in_the_file - KeyError: '1234567893'. The copy's built file: "the same as the real one" | yes: caught. And the build reproduces its file from the cache |
| C3.8 | S3 | 5 pharmacies in their state: no failure in 51 states; In all: 51 states, 84,414 areas, 331,449,281 people, 56,987 pharmacies | yes |
| C3.9 | test_every_correction_has_its_source_and_is_in_the_file | passed, in 1381 | yes |
| C3.10 | tmp/c34.py; clean.sh bc9d4bd | size 6181837 bytes; storage.md's columns; no email address and no phone number in what the phase added | yes |
| C3.12 | S1, all | 1381 passed in all; exit 0 after 228 seconds | yes |
| C3.13 | S4, a new subagent with the first prompt | 4 important, 14 minor | no: round 3 |
Found (S4): important 1: the county comes from the Census answer also where the position is the supplier list's or a correction's; coordinates.md decides by located_by (10 of 134 such rows have another county, e.g. 1992108799, Locust Grove OK, given Delaware County by a Census answer 56 km away). Important 2: in cities, a mapped pharmacy is near almost any point, so the plan's rule can pick a wrong supplier position: 26 took a position over 5 km away, three checked wrong (1346887833 Bronx put in Brooklyn, 1578800058 Floral Park put in East Harlem, 1275601072 Clinton IN put in Terre Haute). Important 3: the search's answer can be another street than the address's (1972869071 Anchorage, 1124052840 Powell OH, 1114934189 Newberry MI); T3.5 says "the street". Important 4: the choice of the 30 by hand isn't T3.6's order, and tmp/tools/by_hand.py can't make it again: the states under 95% were picked in the shell. Minor: 5 Grant City's why is a search, which coordinates.md says doesn't decide; 6 located_by says by_hand for 16 positions from OpenStreetMap, which storage.md wants named for the license; 7 address_key takes a direction as the street's word (48 keys cover two streets); 8 UNIT cuts "RM 1431" and "STE" (Sainte) and a unit before the street; 9 census_answers can return an answer for an older address; 10 the supplier pages and mapped pharmacies have no version in their cache names; 11 a typed 5 that is DECIDE_KM, SOURCE and CORRECTION_FIELDS unused, a comment above the wrong constant, state_fips made twice; 12 correct() moves on any change that isn't "leave out"; 13 tests: county_at = {}.get, no test of the 100 km rule, typed 'county_fips' and "95%", two long lines, an exit code that no longer proves the missing file; 14 e0ec846 reads data/corrections.csv, which comes one commit later; 15 the wiki: the loader doesn't read the file's columns yet, a second run also asks the supplier count, "about ten runs" is too few, "checks 2 to 7", contracts.md doesn't name build.py for MAX_KM_FROM_COUNTY. For the owner: check 6 fails in 41 states (275 unsure over 5 km), and T8.3 allows 10 corrections a state.
Tests changed: none
Commit: nothing changed in git
Database: stopped, port 27128 free
Next: phase 3, round 3: S4's findings, T3.6 again as the phase orders it, S5, C3.3 to C3.7, C3.14
Goal: not met yet. Left: phase 3 round 3 (and a round 4 if S4 finds something important again), then phases 4 to 10

Phase 3, round 3: The positions are right (independent). Turn 12
Reached: S4's four important findings of round 2 fixed, T3.6's choice made by tmp/tools/by_hand.py alone, then S5 and S4 again; C3.3 to C3.7 again
Changed: vaccination_sites/build.py: the Census's county only where located_by is census; same_street() and NOT_NAMES, so the search's answer is on the address's street; address_key() skips a direction; UNIT only after a street name, without RM; census_answers() returns only answers for the address as it is now; correct() refuses a change other than move or leave out, and a correction from openstreetmap.org is located_by openstreetmap; DECIDE_KM here, used by data/state_checks.py; SOURCE and CORRECTION_FIELDS gone; a refresh starts with an empty cache folder (docstring). data/corrections.csv: 3 more moves (1346887833 Bronx, 1578800058 Floral Park, 1275601072 Clinton IN, to the Census's exact match, each 14 to 24 km from the supplier list's point), Grant City and Stanford cite where their position comes from. The file again. plans/usa_data/coordinates.md: the rule's weak spot. Tests: another street, a direction, where a correction comes from, a change that's neither, county_at that fails if asked, the Census's county and the 100 km rule, LOCATED_SHARE. Wiki: places, data, contracts, data-load, access. tmp/tools/by_hand.py: the whole choice, with the states to put first as arguments
| Check | How | Real output | Passed |
| C3.3 | the build's print | With coordinates: 56,042 of 56,987, 98.3% (38 new searches, 2,702 in all; 73 answers refused as another street) | yes: at least 98% |
| C3.4 | tmp/c34.py; S5 | with apart_km 33,633; over 1 km 1,585, 4.7%; over 5 km 356, 1.1%. S5: 1,585 (4.71%), 356 (1.06%), exactly | yes |
| C3.5 | S3 | MS 3 pharmacies with coordinates: 619 of 654, under 95%; MT: 222 of 234; every other state passes; 5 pharmacies in their state: no failure | yes: 2 states, with their reasons (round 1) |
| C3.6 | tmp/tools/people_near.py; S5 | within 5 miles: 306,090,015, 92.3%; within 5 km: 286,868,343, 86.5%. S5: 92.36% and 86.56%, the same with MongoDB's radius, which the app uses on purpose | yes |
| C3.7 | official_lists.py tmp/cache NY CT TX DE | NY kept 96.7% (99.2% in the drug plans); CT 88.6%, the other way 95.9%; TX chain stores 97.9%; DE 93.8% by the file, 95.5% after the rules | yes, as in round 1 |
| C3.12 | S1, all | 1383 passed in all; exit 0 after 238 seconds | yes |
| C3.10 | clean.sh bc9d4bd | no email address and no phone number in what the phase added | yes |
| C3.14 | S5, a new subagent with the second prompt, its own scripts in tmp/review/03 | 200 at random (seed 20261219): to the supplier list's position for the same address, 118 of them: median 0.051 km, 88.1% within 0.2 km, 95.8% within 1 km; to the nearest mapped pharmacy: median 0.97 km (OpenStreetMap maps 20,571 of 56,987). Over 5 km from both: 1922031269 Giant 770 Fredericksburg VA, likely wrong and marked unsure; 1891851002 Burkesville KY, right. "the positions look right" | yes |
| C3.13 | S4 again | 2 important, 9 minor | no: round 4 |
| tests, lint, wiki | tests.sh vaccination_sites data; flake8; wiki/check.py | 193 passed in all, exit 0; exit 0; 0 errors, 0 pages behind | yes |
Found (S4): important 1: the rule for disagreements goes wrong outside cities too: 1578014213 Ogden IA was put in Boone 12.7 km away. Of the 23 that took the supplier list's position over 5 km from the Census's, the cache shows: 18 where the Census matched another street or town (Non_Exact, or another ZIP code), where the supplier list was right in every case S4 looked at; and 5 exact Census matches in their own ZIP code: Ogden and 1841390044 Livingston NJ (the Census is right), 1891737367 John Day OR (S4: the supplier list is right), and 1013183219 and 1366485195 Moorpark CA (not known). These 5 are looked up by hand in round 4, and the "in cities" wording corrected. Important 2: five pharmacy names are a person's full name; not a fault: the registry has them as organizations, and the workflow says "The names of pharmacies, schools and libraries stay, also when they're named after a person." Minor: 3 four corrections cite the Census's page and one the supplier list's, the tools themselves: stays, since the reason is the exact match in the right town against a point in another, which the page shows; 4 the stand-ins of the choice by hand: stays, written in the script; 5 address_key drops a direction that is the street's whole name (SOUTH ST); 6 same_street() compares with the suite on, and a street of only common words never matches; 7 an Overpass timeout answers 200 with a remark and would be cached; 8 census_county() isn't in the plan's county table, and a parameter hides its name; 9 check 7 can't check Eckerd from the file, which has no legal name (C2.5 checked it from the registry); 10 tests: the file's row length, test_the_county depends on the states that are on, typed keys; 11 two unused path parameters, and the search's limit stops without a word. S5 also: check 6 fails in about 40 states (276 unsure over 5 km): known, the phase caps the work by hand at 30, and phase 8 writes down each state's failures; only 5 rows are by_hand since 15 corrections are from OpenStreetMap.
Tests changed: test_which_answers_of_the_search_count: the answers have a road now, and another street is refused (a new row); test_the_same_address_needs_the_same_street: 2 asserts more; test_corrections_are_applied: a second move from OpenStreetMap, and a wrong change; test_the_county: county_at fails if asked, areas_qry.COUNTY_FIPS. New: test_the_census_county_counts_for_its_position_and_100_km
Commit: af406e7 Take the county and the search's answer only where they belong, and correct three positions by hand; 9d0fc2d Name the rule for disagreements' weak spot in cities; 0eff5d9 Describe the county, street and correction rules of the build step in the wiki
Database: stopped, port 27128 free
Next: phase 3, round 4
Goal: not met yet. Left: phase 3 round 4 (and more if S4 finds something important, at most round 6), then phases 4 to 10

Phase 3, round 4: the exact Census matches that a far supplier position replaced, and the review's minor findings. Turn 13
Reached: the 5 exact Census matches looked up by hand, S4's minor findings of round 3 fixed, S4 again
Changed: data/corrections.csv: 1578014213 Ogden IA and 1841390044 Livingston NJ moved to the Census's exact match (a subagent, 6 web requests: the Census's points are in those towns, the supplier list's in Boone and Irvington); 1013183219 and 1366485195 Moorpark CA stay at the supplier list's position, which a mapped Walgreens 100 m away confirms; 1891737367 John Day OR stays at the supplier list's, which is in the town. vaccination_sites/build.py: address_key() keeps a direction that is the street's name (South St); same_street() without the unit, and for a street of common words its longer words; Overpass's remark counts as a failed try; the search's limit prints what wasn't searched; county_of()'s parameter is address_county; read_corrections() and read_pharmacies() without an unused path. Tests: the file's rows have every column; test_the_county from New York's areas, without a repeated assert; a direction that names a street; test_the_same_street; constants instead of typed keys. plans/usa_data/coordinates.md: where the rule goes wrong (26 over 5 km: 18 where the Census matched another street or town, the supplier list right; 8 exact matches, the Census right 5 times, corrected, and wrong 3 times), and the county near a state line. Wiki: places, data, contracts, data-load, access
| Check | How | Real output | Passed |
| the five | the cache's Census answers, the subagent's lookups | Ogden: Census 42.039098,-94.030905 in Ogden, supplier list's in Boone 12.7 km away; Livingston: Census in central Livingston, supplier list's 13 km southeast; Moorpark x2: OpenStreetMap node 5583553353, Walgreens, 100 m from the supplier list's, the Census's 7.2 km east; John Day: the supplier list's point is in the town, the Census's 35 km north | the 2 corrected, the 3 kept |
| C3.3 | the build's print | With coordinates: 56,051 of 56,987, 98.4% | yes |
| C3.4 | tmp/c34.py | with apart_km 33,599; over 1 km 1,582, 4.7%; over 5 km 355, 1.1% | yes |
| C3.5, C3.8 | S3 | 3: MS 619 of 654, MT 222 of 234 under 95%; 5: no failure | yes |
| C3.6 | people_near.py | within 5 miles: 306,097,123, 92.4%; within 5 km: 286,872,100, 86.6% | yes |
| C3.12 | S1, all | 1388 passed in all; exit 0 after 213 seconds | yes |
| C3.10 | clean.sh bc9d4bd, in the Bash tool | no email address and no phone number in what the phase added; exit 0 (a first try from PowerShell ran WSL's bash, whose git can't read the worktree, and doesn't count) | yes |
| S2 | npm run lint, test, build | lint exit 0; Test Files 46 passed (46), Tests 578 passed (578); built in 490ms, exit 0 | yes |
| tests, lint, wiki | tests.sh vaccination_sites data; flake8; wiki/check.py | 198 passed in all, exit 0; exit 0; 0 errors, 0 pages behind | yes |
| C3.13 | S4 again | 3 important, 5 minor | no: round 5 |
Found (S4): important 1: a slow Overpass failure (a remark after [timeout:110], or 120 s with no answer) uses up a run in about 3 tries, and the tries aren't remembered, so a state that always fails never reaches the second server and never goes without, and the file is never written. Important 2: a direction with a period, "N.", isn't one, so 185 pharmacies that the supplier list has at the same house number and ZIP code don't match it; and "1 N STATE ST" and "1 NORTH STATE ST" don't match each other. Important 3: check 7 only looks for names that start with RITE AID; a Rite Aid store named by its legal name would be "ECKERD CORPORATION", which the file can show, so the earlier reason for leaving Eckerd out of check 7 was wrong. Minor: 4 "a refresh starts with an empty cache folder" would ask the Census and the search again for every address, though only the supplier list's pages and the mapped pharmacies lack a version; 5 at the search's limit, break also skips later pharmacies whose answers are kept; 6 the fallback of same_street() counts long common words such as EAST or STREET as a name; 7 test_a_state_without_its_area_file_fails passes on NY's own check 6, not only on CT's missing file; 8 'ISO3166-2-lvl4' typed in a test. What holds, by S4: the county, the answers for the current address, UNIT, the corrections, the shared constants, Overpass's remark, the file.
Tests changed: test_which_answers_of_the_search_count, test_the_same_address_needs_the_same_street (more asserts), test_the_county (New York's areas, one repeated assert less), test_every_row_of_the_file (every column), test_the_census_county_... (constants). New: test_the_same_street
Commit: 4b8b0a2 Keep a direction that names a street, read Overpass's remarks, and correct Ogden and Livingston by hand; 92e1cf7 Say where the rule for disagreements goes wrong, and how a county is found near a state line; f89f344 Say in the wiki where the rule for disagreements goes wrong, and how streets and Overpass are read
Database: stopped, port 27128 free
Next: phase 3, round 5: S4's eight findings, then S4 again (round 6 is the last allowed)
Goal: not met yet. Left: phase 3 round 5 (and round 6 if needed), then phases 4 to 10

Phase 3, round 5: Overpass's tries, directions with a period, Eckerd in check 7, and the review's minor findings. Turn 14
Reached: S4's eight findings of round 4 fixed, then S4 again
Changed: vaccination_sites/build.py: Overpass's failed tries counted in a .tries file per state, so the next run goes on with the next try and a state goes without after four on each server; _words() drops stops and writes a direction in letters; address_key() skips a direction unless a street type follows; same_street() for a street of only common words needs the road's words, but for STREET_TYPES; the search's limit skips only what wasn't asked; the refresh note. data/state_checks.py: check 7 also fails a name that is ECKERD. Tests: the two Overpass tests, a direction with a stop and written out, the fallback of same_street(), Eckerd, the missing area file on CT alone, OSM_STATE. Wiki: places, data
| Check | How | Real output | Passed |
| C3.3 | the build's print | With coordinates: 56,062 of 56,987, 98.4%; with the Census, found: 54,783 of 56,989, 96.1% | yes |
| C3.4 | tmp/c34.py | with apart_km 33,874; over 1 km 1,609, 4.7%; over 5 km 361, 1.1% | yes |
| C3.5, C3.8 | S3 | 3: MS 619 of 654, MT 222 of 234; 5: no failure | yes |
| C3.6 | people_near.py | within 5 miles: 306,122,145, 92.4%; within 5 km: 286,887,345, 86.6% | yes |
| C3.7 | official_lists.py | NY 96.7% (99.2%); CT 88.6%, 95.9%; TX chain stores 97.9%; DE 93.8% (95.5% after the rules) | yes |
| C3.12 | S1, all | 1392 passed in all; exit 0 after 316 seconds | yes |
| C3.10 | clean.sh bc9d4bd | no email address and no phone number in what the phase added; exit 0 | yes |
| far supplier positions | tmp/far.py | 21 over 5 km; over an exact Census match in its ZIP code only the three looked up in round 4 | yes |
| tests, lint, wiki | tests.sh vaccination_sites data; flake8; wiki/check.py | 202 passed in all, exit 0; exit 0; 0 errors, 0 pages behind | yes |
| C3.13 | S4 again | 2 important, 6 minor | no: round 6 |
Found (S4): important 1: writing a direction in letters made "SOUTHWEST FWY" a direction and a type, so the search's answers "Southwest Freeway" were refused and "24224 NORTHWEST FWY" no longer matched the supplier list's "NORTHWEST FRWY": 10 Houston pharmacies lost a right position, 10 Census positions lost their comparison, and one moved 1.2 km. Important 2: skipping a direction puts N and S under one key: 37 pharmacies compared with the opposite side, two confirmed wrong (1548282338 La Habra CA at the Walmart 2.0 km away, 1275602062 Altamonte Springs FL at another road's point 2.8 km away), and 7 falsely unsure (1992076590 Jackson TN at 6.9 km fails Tennessee's check 6). Both are done in another way than T3.2 and T3.5 say. Minor: 3 a .tries file stays after a success, and the refresh note doesn't name it; 4 a cut-off answer (http.client.IncompleteRead) isn't counted as a failed try; 5 NOMINATIM_MOST counts the kept answers, so a refresh that keeps them has few searches left; 6 check 7 needs startswith for "ECKERD CORPORATION #10825"; 7 the wiki says when a store gets its legal name not quite right; 8 the wiki's tests list misses the new tests. Holds, by S4: the counted tries, "N." as N, Eckerd in check 7, the refresh note's two caches, the search's limit, the fallback for State St and East Blvd.
Tests changed: test_a_state_without_its_area_file_fails: main(['CT']) alone, and no copy of New York's file, so its exit code shows the missing file only; test_each_pharmacy_check_finds_its_fault: a row named ECKERD, so 6 rows; test_the_same_address_needs_the_same_street and test_the_same_street: more rows. New: test_overpass_goes_on_with_the_next_try, test_a_state_goes_without_after_every_try
Commit: 6fc5c16 Count Overpass's tries across runs, read directions with a stop, and look for Eckerd in check 7; 0e234e2 Say in the wiki how directions, Overpass's tries, refreshes and Eckerd are handled
Database: stopped, port 27128 free
Next: phase 3, round 6, the last allowed: address_key() as T3.2 says it (the first word after the number, without stops), a key that two places over 1 km apart share gives no position, same_street() reads directions as in 4b8b0a2 with round 5's fallback, and the minor findings. If S4 then still finds something important, the run stops
Goal: not met yet. Left: phase 3 round 6, then phases 4 to 10

Phase 3, round 6: the address as T3.2 says it, the street as T3.5 says it, and the review's minor findings. Turn 15
Reached: address_key() as T3.2's words say it; by_address(); same_street() and directions; the minor findings of round 5; one wrong supplier match corrected by hand; S4, the phase's last review
Changed: vaccination_sites/build.py: address_key() is the house number, the ZIP code and the first word after the number, in small letters, without stops; by_address() gives no point to a key that two places over SAME_KM apart share; _words() no longer writes directions in letters, and DIRECTIONS has the written-out ones again; a .tries file goes once its state is read; http.client.HTTPException counts as a failed try; the comment of NOMINATIM_MOST; the refresh note names the .tries files. data/state_checks.py: check 7 with startswith(ECKERD). data/corrections.csv: 1275197766 Medley FL to the Census's exact match (its first word NW matched 9675 NW 41ST ST, another street, in the cache). plans/usa_data/coordinates.md: what the match by the first word misses. Tests: the address key by T3.2 (N. and N alike, N and S Highland apart, NORTHWEST FWY and FRWY alike), test_two_places_with_one_key_give_no_position, SOUTHWEST FWY against Southwest Freeway Frontage Road, a .tries file gone after a success, a cut-off answer counted, ECKERD with a number. Wiki: places, data, contracts, data-load, access
| Check | How | Real output | Passed |
| S4's cases | the file after the build | the 10 Houston pharmacies have their positions back (9 openstreetmap, 1619164498 supplier_list); 1548282338 La Habra census, 0.7 km; 1275602062 Altamonte Springs at its own supplier row 200 W STATE ROAD 436, 28.66179,-81.39093; 1992076590 Jackson TN census, 0.0 km, not unsure | yes |
| C3.3 | the build's print | With coordinates: 56,050 of 56,987, 98.4%; with the Census, found: 54,713 of 56,989, 96.0% | yes |
| C3.4 | tmp/c34.py | with apart_km 33,309; over 1 km 1,570, 4.7%; over 5 km 350, 1.1% | yes |
| C3.5, C3.8 | S3 | 3: MS 619 of 654, MT 221 of 234; 5: no failure | yes |
| C3.6 | people_near.py | within 5 miles: 306,077,811, 92.3%; within 5 km: 286,821,528, 86.5% | yes |
| C3.7 | official_lists.py | NY 96.7% (99.2%); CT 88.6%, 95.9%; TX chain stores 97.9%; DE 93.8% (95.5% after the rules) | yes |
| C3.12 | S1, all; then tests.sh vaccination_sites data after the Medley correction | 1394 passed in all, exit 0 after 225 seconds; 204 passed in all, exit 0 | yes |
| C3.10 | clean.sh bc9d4bd | no email address and no phone number in what the phase added; exit 0 | yes |
| far supplier positions | the file against the cache | 21 over 5 km; over an exact Census match only 1275197766 Medley FL (another street, corrected) and the three looked up in round 4 | yes |
| lint, wiki | flake8; wiki/check.py | exit 0; 0 errors, 0 pages behind | yes |
| C3.13 | S4, the last review | 1 important, 3 minor | no |
Found (S4): important 1: round 6 took the direction letters out of _words() but kept round 5's fallback in same_street(), which compares the street's words with the road's; Nominatim writes directions out, so "S STATE ST" no longer matches "South State Street", and 6 answers that are a house number on the address's street, in its state and ZIP code, are refused: 1104930171 Chicago IL, 1285716076 Saint Ignace MI, 1396506846 Alliance OH, 1982850772 Athens OH, 1598783011 Waterford CT, 1700176591 East Greenwich RI. They have no coordinates now, and no test covers it. A task done in another way than T3.5 says. Minor: 2 the test of by_address() and build.py type 'street' and 'zip', which STREET_NAME and ZIP_CODE hold; 3 _street_words() has one caller now; 4 SAME_KM's comment names only the rule for disagreements, though by_address() uses it too. Holds, by S4: address_key() as T3.2 says it, by_address() (28 keys dropped, every pharmacy they touch still located), La Habra and Altamonte Springs, no new far position, the file's numbers, the .tries file and the cut-off answer, check 7, the docs.
Tests changed: test_the_same_address_needs_the_same_street: by T3.2's rule now, so "1 N MAIN ST" no longer equals "1 MAIN ST", and the asserts of round 5 that skipped or rewrote directions are gone; test_each_pharmacy_check_finds_its_fault: ECKERD with a number; test_a_state_goes_without_after_every_try: a cut-off answer too; test_overpass_goes_on_with_the_next_try: the .tries file is gone. New: test_two_places_with_one_key_give_no_position, a row of test_the_same_street
Commit: b910f63 Match the supplier list by the first word after the number, as the build says, and give no point where one key has two places; d048021 Say what the supplier list's address match misses, and how it's guarded; a9637a9 Say in the wiki how the supplier list is matched, and how check 7 finds Eckerd
Database: stopped, port 27128 free
Next: none. Phase 3 still has an important finding after six rounds, so the run stops, as goal.md and the workflow say
Goal: stopped, it can't be met in this run

Restart, turn 16: the goal was started again on 2026-12-20, with goal.md unchanged
Reached: the workflow's "Start of a run", and the first round that isn't ticked
Changed: nothing in git; tmp/tracker.md: Turns 16; COMPLETION_TASKS.md: item 14's note, its Turns, and the line "Last updated"
| Check | How | Real output | Passed |
| goal.md | git status and git diff in the main folder | HEAD 2a63c55, clean, no change in build_package | unchanged |
| The worktree | git rev-parse --show-toplevel; git branch --show-current | the main folder's path, ending in .claude/worktrees/usa-data (shortened here, since the repo takes no path outside the worktree); worktree-usa-data; workflow.md there | yes |
| An unfinished round | git status --short; git rev-parse origin/worktree-usa-data | nothing changed; HEAD and origin both a9637a9 | yes |
| The database | stop.sh | port 27128 is free | yes |
| The push lock | git push --dry-run origin HEAD:refs/heads/not-allowed | REFUSED: from this worktree, only worktree-usa-data can be pushed, and only to origin | yes |
| What the run needs | wsl test of mongod and the venv; node --version; gh auth status | ready; v22.24.0; logged in | yes |
| The first round not ticked | tmp/tracker.md | phase 3: rounds 1 to 6 ticked, C3.13 open | none left |
Found: phase 3 has had its six rounds, and the last S4 left one important finding: same_street()'s fallback no longer reads S as SOUTH, so 6 right answers of the search are refused (1104930171 Chicago IL, 1285716076 Saint Ignace MI, 1396506846 Alliance OH, 1982850772 Athens OH, 1598783011 Waterford CT, 1700176591 East Greenwich RI). goal.md and the workflow allow at most six rounds and stop a phase with an important finding after them. goal.md is unchanged and the restart added no allowance, so the stop holds.
Tests changed: none
Commit: nothing changed in git
Database: stopped, port 27128 free
Next: none, until the owner allows phase 3 a seventh round
Goal: stopped, it can't be met in this run

Phase 3, round 7: same_street() reads a direction and its letters alike (a seventh round, allowed by the owner). Turn 27
Reached: round 6's important finding fixed, within the owner's allowance: in same_street()'s fallback, for a street of only common words, a direction's letters read as the word that the search writes; S4 again
Changed: vaccination_sites/build.py: DIRECTION_WORDS, a direction's letters and their word; DIRECTIONS made from it, the same set as before, so NOT_NAMES is unchanged; same_street()'s fallback reads both sides through DIRECTION_WORDS. vaccination_sites/tests/test_build.py: three rows of test_the_same_street. vaccination_sites/built_data/pharmacies.csv: the six pharmacies have their positions back. Wiki: places
| Check | How | Real output | Passed |
| the six | the file against round 6's | 6 rows changed and no other: 1104930171 Chicago IL, 1285716076 Saint Ignace MI, 1396506846 Alliance OH, 1598783011 Waterford CT, 1700176591 East Greenwich RI, 1982850772 Athens OH, each openstreetmap, in the county of its town (17031, 26097, 39151, 09011, 44003, 39009) | yes |
| C3.3 | the build's print | With coordinates: 56,056 of 56,987, 98.4%; no new search | yes |
| C3.4 | tmp/c34.py | with apart_km 33,309; over 1 km 1,570, 4.7%; over 5 km 350, 1.1% | yes |
| C3.5, C3.8 | S3 | 3: MS 619 of 654, MT 221 of 234 under 95%; 5: no failure; 6 fails in 38 states, as before | yes |
| C3.6 | people_near.py | within 5 miles: 306,082,097, 92.3%; within 5 km: 286,821,528, 86.5% | yes |
| C3.10 | the file; clean.sh bc9d4bd, in the Bash tool | 6,180,180 bytes, the 12 columns of storage.md, CSV text; no email address and no phone number in what the phase added, exit 0 | yes |
| C3.12 | S1, all | 1397 passed in all; exit 0 after 247 seconds | yes |
| S2 | npm run lint, test, build | lint exit 0; Test Files 46 passed (46), Tests 578 passed (578); built in 634ms, exit 0 | yes |
| tests, lint, wiki | tests.sh vaccination_sites; flake8 vaccination_sites data; wiki/check.py | 91 passed in all, exit 0; exit 0; 0 errors, 0 pages behind | yes |
| C3.13 | S4, a new subagent with the first prompt | no important finding, 10 minor | yes |
Found (S4): no important finding. Minor: 1 same_street()'s first branch takes no account of directions, so about 9 answers for a street sit on its other half, 0.3 to 2 km off (such as 905 and 102 S PIERCE ST, Alma GA, at North Pierce Street): stays, T3.5 takes an answer for the street, whose point can be anywhere along it, and the seventh round was allowed only for the fix; 2 a street of only a type and a direction, such as PARKWAY N, now equals North Street: stays, the 6 such rows have the right road today; 3 to 5 round 6's typed 'street' and 'zip', _street_words() with one caller, and SAME_KM's comment: stay, outside the allowance; 6 check 6 reads the rounded apart_km, so 5.01 to 5.04 km reads 5.0 and passes (4 rows, no state's result changes): stays, the file keeps 0.1 km as T3.8 says; 7 test_a_state_without_its_area_file_fails lost round 4's assertion that NY passes check 1 in the same run: not a loosened test, since test_every_county_adds_up_in_the_files[NY] checks NY's check 1, main() checks each state on its own, and the change made the exit code show CT's missing file alone; 8 an address missing from a Census answer is sent again only on the next run, which the run doesn't say: stays, outside the allowance, and none is missing in the cache; 9 supplier_positions() asks for the count on every run: stays, the refresh note deletes the pages; 10 the geo test of nearest(), the why of 1750089686 (the supplier list's dataset page, not the pharmacy's), e0ec846's tests needing 1932349's file, a run up to 30 s past TIME_LIMIT: stay, outside the allowance. Holds, by S4: the six, DIRECTIONS and NOT_NAMES unchanged, settle(), address_key(), by_address(), Overpass's tries, the corrections, the county, the file, checks 2, 3, 5, 6 and 7, Python 3.13, nothing that records people
Tests changed: test_the_same_street: three new rows: S State St is South State Street, not North State Street, and NW State St is Northwest State Street
Commit: b96c7be Read a direction's letters as its word where a street has only common words; 885c1c0 Say in the wiki how a street of only common words is matched with its direction
Pushed: 885c1c0 to origin/worktree-usa-data
Database: stopped, port 27128 free
Next: phase 4, round 1, in a new session, as the owner said. First, this turn moves the tracker and these reports into plans/usa_data/build_package/state/, as the owner asked
Goal: not met yet. Left: phases 4 to 10

The state folder, turn 28: what a new session needs, from research and a reference repo (the owner's decision D3)
Reached: the state folder made ready for a new session: a status line and the next step with what it needs, the history of every round, the lessons of the environment, numbered decisions, what waits for a later phase, a read order, and a check at a session's start that the tests still pass
Changed: on master, cca8c67: state/README.md (the files, the rules, the read order), workflow.md (Start of a run: the read order, and step 5, the check that the tests still pass; the state's rules), README.md and handoff.md; merged into the branch as a21f9a4. In state/: history.md and lessons.md, new; open_items.md and decisions.md rewritten; the tracker's Turns
| Check | How | Real output | Passed |
| the package edits | a script that changes nothing unless every old text is there once, tried on a copy first | workflow.md, README.md, handoff.md: changed | yes |
| master | the tests of the push of cca8c67 | wiki: success, build: success | yes |
| the state files | the phone and email pattern of clean.sh, and a search for paths outside the worktree and for the private repo's name | no line found | yes |
| wiki | wiki/check.py | 0 errors, 0 pages behind | yes |
Found: from Anthropic's article on long-running agents: a progress file and the git log read first, a list of the work whose boxes are only ticked, and a quick test at a session's start against what the last session left broken. From the reference repo's dev folders: an entry file with a read order and a dated status line, an append-only log, a list of what waits for which phase, numbered decisions that stay visible when changed, and "the code wins" over a file. Its weakness, the same facts restated in several files that drifted apart, and state kept outside git, is avoided: each fact here stands in one file, in git
Tests changed: none
Commit: cca8c67 Give the build's state a history, its lessons, a read order and a check at a session's start (master); a21f9a4 the merge; then the state's own commit
Pushed: at the end of the turn, with the state
Database: not started, port 27128 free
Next: phase 4, round 1, in a new session
Goal: not met yet. Left: phases 4 to 10

The state folder, turn 29: a dry run of a new session, and what it found
Reached: a fresh reviewer that knew nothing of this conversation read the package and the state as the next session would, read only, and reached phase 4, round 1 without guessing; what it found is fixed
Changed: on master, 0478391: workflow.md (a turn ends with the state's commit and push, then the printed report with its "Goal:" line; the state's commit message starts with Record; a round is ticked when its report is written; a phase's box gets its start commit; Turns goes up at the start of every turn; the start check's results go into the round's report, and the database may stay up for the round; a change to code brings the wiki up to date) and state/README.md (the same); merged into the branch as 0c67803. In state/: lessons.md (tmp/tools can't be copied again, so stop instead; S4's fallback; the numbers in brackets), open_items.md (the status, the floor of 1,322 tests, the phase's start, the database), history.md, the tracker's Turns
| Check | How | Real output | Passed |
| the dry run | a new subagent, read only, from the goal line to the first change of phase 4, round 1 | its steps reach phase 4, round 1, with Turns 29 and (from HEAD); 8 problems and 4 gaps | all fixed, but the S4 row, whose fallback covers it, as lessons.md now says |
| tmp/tools | each file against the package's tools/ | changed: clean.sh, county_numbers.py, pilot.py, settings.sh, up.sh; only in tmp/tools: by_hand.py, official_lists.py, people_near.py, sitecustomize.py; the package's settings.sh has PYTHONPATH="$PWD", the run's "$PWD:$PWD/tmp/tools" | the lesson corrected |
| C0.4 | tmp/before/tests.txt | 1322 passed in all; tests: exit 0 after 231 seconds | the floor named in open_items.md |
| the package edits | the script, tried on a copy first | workflow.md, state/README.md: changed | yes |
| master | the tests of the push of 0478391 | wiki: success, build: success | yes |
| the state files | the phone and email pattern of clean.sh, and a search for paths outside the worktree and the private repo's name | 0 lines, 0 lines | yes |
Found: the dry run's most serious point: lessons.md said that a lost tmp/tools could be copied again from the package, which would have brought back a settings.sh that doesn't load sitecustomize.py, the guard for port 27017. Fixed: the lesson says to stop instead. The rest: the turn's "Goal:" line came before the state's push; the commit message rule and the README's check disagreed; "only ticked or added" against the phase's start commit; the README's "before the first command" against the commands of Start of a run; the floor of 1,322 tests was missing; the phase's start could be read as 885c1c0; the wiki step was only in CLAUDE.md; when Turns goes up and where the start check is reported were not said
Tests changed: none
Commit: 0478391 Settle the order of a turn's end, the tracker's rules and the wiki step, as a dry run of a new session found (master); 0c67803 the merge; then the state's own commit
Pushed: at the end of the turn, with the state
Database: not started, port 27128 free
Next: phase 4, round 1, in a new session
Goal: not met yet. Left: phases 4 to 10
