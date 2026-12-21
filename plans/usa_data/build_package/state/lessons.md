# Lessons

What the run learned about this computer, its tools and its sources, each with what to do instead. Read it at the start
of a session, as `README.md` says. Add a line when a new trap costs a try; change a line when it's no longer true.

## The session and the shells

- A `cd` into another folder in the Bash tool moves the whole session there. Use paths from the worktree's top, a
  subshell, or `npm --prefix frontend`.
- `EnterWorktree` with a relative path fails when the session already stands in the worktree. Give the full path. If it
  answers that it's the current folder, the session is already there.
- Git Bash rewrites arguments that start with `/` before WSL sees them. Use paths relative to the worktree, or
  `export MSYS_NO_PATHCONV=1` for `/mnt/` paths.
- Inside `wsl.exe -d Ubuntu -- bash -c '...'`, `$` and quotes break easily. Put more than one WSL command into a
  script under `tmp/` and run it with `bash tmp/<script>.sh`.
- `clean.sh` (S6) runs in the Bash tool. From PowerShell, `bash` is WSL's, whose git can't read the worktree.
- `python wiki/check.py` runs in PowerShell, since it calls git on Windows.
- Some files have Windows line ends. A script that replaces several lines at once misses them: use the Edit tool, or
  read with `\r\n` turned into `\n` and write back as it was.
- In JavaScript, a replacement string reads `$'` and `$&` as special. Pass a function: `text.replace(old, () => new)`.
- `git rm` stages the removal at once, so the next commit takes it, whatever `git add` names. Delete with `rm`, and
  name the path in the `git add` of the commit it belongs to.
- Chrome's screenshot tool reads a relative `filePath` from the main folder: give the full path into the worktree's
  `tmp/`. Its window stays at least 485 px wide, so for 390 px emulate the viewport.
- `npm --prefix frontend exec -- vitest` leaves a `node_modules/` of caches at the worktree's top, and its tests read
  the docs from the wrong folder. Run one test file with `npm --prefix frontend test -- <file>`.
- Git converts Windows line ends here (`core.autocrlf`). A raw file that has them stays byte for byte only with a line
  in `.gitattributes`, such as `candidate_sites/raw_data/*.txt -text`. `git ls-files --eol` shows how git keeps it.
- A `cd` in a Bash command moved the session again, into `tmp/downloads`. Download with `-o <path>` from the top.
- S1 took over 10 minutes in phase 5, and about 4.5 since phase 6 read only `TEST_STATES`: give it the timeout of
  600000. If the Bash tool moves it to the background, wait for its notice, and run nothing else on the database
  meanwhile.
- Stopping `npm run preview` as a task leaves Vite listening. Find the process on the port, check its command line,
  and stop it.

## The checks

- The skill `code-review` with `medium <commit>` reviews that commit itself, not the diff since it. So for S4 it
  counts as a skill that can't be used, and S4 is the workflow's fallback: a new subagent with its first prompt.
- S4's subagent took 10 minutes for phase 4. Start it in the background after the round's commits, run the checks
  meanwhile, and change no file it reads. Its report arrives between two tool calls; a short `sleep` lets it in.
- The wiki tracks the packages' READMEs too: a change to one leaves its pages behind. Run `wiki/check.py` and commit
  the wiki before S4 starts, since S4 reads the whole diff.
- Two reviewers may ask for opposite things: round 5's S4 wanted check 10's sentence written out in its test, round
  7's called that typed in. The workflow's own words decide, here "expected values come from a constant".
- `load.sh` loads the areas of the states in `states_on.txt` only, but the pharmacies and the places of every state,
  so it refreshes every state's sites without turning a state on.
- `/usr/bin/time` in a `wsl.exe -- bash -c '...'` command needs `export MSYS_NO_PATHCONV=1` too, or Git Bash makes it
  a Windows path.
- `sed -i` rewrites a file's line ends. A file that git keeps with CRLF (`git ls-files --eol` shows `i/crlf`) then
  differs on every line: put CRLF back before the commit.
- Start S4 only after S1 has passed: in phase 5, round 5, S1 found a regression after S4 had started, and S4 had to
  be stopped and started again on the corrected code.
- An S1 that's stopped before its end leaves what its fixtures stored in `seDB_test`, since their teardowns never
  run. A site with an owner then stays, because the loader keeps people's own sites, and the server's access tests
  fail (17 == 18 in turn 44). The failed run's teardowns drop it: run S1 again before looking for a bug.
- Undo a break made on purpose with `git checkout` only once the fix it tries is committed: a checkout before that
  takes the fix away too, and the tool refuses it.
- A reviewer may call a finding minor and still name a project rule, or the other way round. The workflow's definition
  of "important" decides, and the report says why.
- Python, `make` and the tests only through `tmp/tools`. The venv adds the main folder to `sys.path`, and
  `sitecustomize.py` takes it out again and pins MongoDB to port 27128. Without it, a test once wrote to port 27017.
- `tests.sh` without folders takes about 4 minutes. Two sessions that run it at once disturb each other.
- S3 exits with 1 while check 6 fails in 38 states. That's known: read the lines for checks 1, 2, 3, 5 and 7.
- A number in brackets after a check's range, such as "(46)" in C4.3, is what the plan found when it was written. The
  range is what passes.

## The sources

- A step that takes long keeps what it found in `tmp/cache` and stops after 9 minutes with exit 3. Run it again until
  it says it's done. Never in the background.
- The Census Geocoder needed 420 seconds for a batch of 5,000 once. 180 timed out.
- Overpass answers 406 to curl's own `User-Agent`: send "usa-data-build/1.0". A query that runs out of time answers
  200 with a `remark`, which counts as a failed try.
- Git Bash's curl refuses the certificate of pharmacy.texas.gov. WSL's curl fetches it.
- Overpass's first server was "at capacity" for a whole day, and its second only gave errors: 9 states used their 8
  tries and went without. Waiting between runs didn't help. The tries are counted in `.tries` files in the cache.
- nces.ed.gov reset every connection for about an hour after a 30 MB download and a few quick requests. Wait, and
  don't send more meanwhile.
- The NCES text files are UTF-8 (sources.md says Latin-1, wrongly), the IMLS outlets Windows-1252, not Latin-1, and
  HD2024.csv UTF-8 with a byte-order mark.
- OpenStreetMap's search finds no street with a suite or unit in it, and writes directions out: "S" is "South".
- The Overpass answers in `tmp/cache/osm_pharmacies_<code>.json` are bare points, with no name or ID. To name a
  mapped store for a correction, search OpenStreetMap for its name and town: the answer has its `osm_type` and
  `osm_id`.
- A match of OpenStreetMap's search by a word of the name needs a list of generic words: "AVE" once matched "5th
  Ave Pharmacy" with "8th Ave Pharmacy". Read every match before it becomes a correction.
- A CVS with a number from about 16000 up is often inside a Target: its address is the Target's, which
  OpenStreetMap's search finds by the address.
- The Census Geocoder's `geographies/coordinates` gives a point's ZIP code area ("2020 Census ZIP Code Tabulation
  Areas") and its town ("Incorporated Places"), one request at a time, at no cost to OpenStreetMap's limit.
- `states/raw_data/states.csv`'s first column is the code; the second is the latitude.
- A ZIP code area isn't the postal ZIP code, and a road can be the line between two (Culebra Rd in San Antonio,
  Route 70 in Cherry Hill). Weigh a point's ZIP code area together with how good the Census's match is: an exact
  match on the right street wins, and a match that drops the street's direction can be on another street.
- `vaccination_sites/build.py`'s `same_street()` takes the pharmacy's whole street, with its number, and the other
  road without one. It doesn't compare directions.
- A correction at the Census's own point makes the row `by_hand`, and the build then takes the nearest area's
  county, not the Census's: Laurelville OH changed county without a move.
- `py.sh -I` drops `PYTHONPATH`, so the repo's modules don't import. A script of the run's own in `tmp/scripts` runs
  without `-I`.

## What can't be made again

- `tmp/cache` (37 MB) holds every answer the build looked up, among them 2,711 of the 3,000 searches that
  OpenStreetMap allows, and `tmp/before` holds phase 0's numbers, which phase 4 compares with. Neither is in git.
  Keep the worktree until the pull request is merged: `.claude/builds.mjs` deletes it only then.
- `tmp/tools` is no longer the package's `tools/`. Phase 0, round 2 fixed `settings.sh` and `up.sh`, phase 1, round 2
  fixed `clean.sh`, `county_numbers.py` and `pilot.py`, and four are the run's own (`sitecustomize.py`,
  `by_hand.py`, `official_lists.py`, `people_near.py`). Phase 0's copy would bring back a `settings.sh` that doesn't
  load `sitecustomize.py`, and so the guard for port 27017 would be gone. Never copy them again: if `tmp/tools` is
  missing, stop, as for anything that "Start of a run" needs. `tmp/c34.py`, which counts C3.4, is the run's own too.
- The repo takes no phone number, no email address, and no path outside the worktree, in `state/` too.
