# Workflow

How the run works. It's one session, started with `/goal plans/road_reach/build_package/goal.md`, and
[goal.md](goal.md) is its goal. It works through the ten files in [phases](phases), and nobody is there to answer. So
every rule it needs is here or in a phase file.

"The run" is that session, "the owner" is the owner of the repo.

## Who does what

| Who | What |
| --- | --- |
| The run | Plans each round, changes the code and the data, runs the checks, commits, and keeps the tracker and the reports |
| A new subagent for each independent review | Reads and judges. It never changes anything in the repo: [Independent reviews](#independent-reviews) |
| The owner | Nothing while the run works. Before and after it: [handoff.md](handoff.md) |

## Where things are

| Where | What |
| --- | --- |
| `plans/road_reach/` | The road plan. It says what to build and why. This build follows it, except where [README.md](README.md#what-this-build-does) says otherwise |
| `plans/road_reach/build_package/` | This package. The run changes only its folder `state/` |
| `plans/road_reach/build_package/state/` in the worktree, called `state/` | Where the build stands and how it got there: `open_items.md`, `tracker.md`, `history.md`, `reports.md`, `lessons.md` and `decisions.md`, as its README says. In git, and pushed at the end of every turn, so the owner can follow it |
| `.claude/worktrees/road-reach` | The worktree, on the branch `worktree-road-reach`. The run works only here |
| `tmp/` in the worktree | Git doesn't see it, and it's deleted with the worktree. `tools/` (the tools), `before/` and `after/` (numbers to compare), `review/` (the reviewers' scripts), `shots/` (the pictures of the pages) |
| `~/.cache/road-reach` in WSL, called W | What's too big for `tmp/`: the run's own MongoDB (`db/`), the engine's own Python (`engine/`), and the build step's cache (`cache/`): the region's roads, the county being prepared, and each county's rows. Deleted at the end |

Paths in commands are from the worktree's top folder. Never `cd` into another folder of the repo: that moves the
whole session there.

## Start of a run

1. **Into the worktree.** From the main folder, `git worktree list` shows whether `.claude/worktrees/road-reach` is
   there.
   - If it isn't, call `EnterWorktree` with the name `road-reach`. It makes the branch `worktree-road-reach` from
     `origin/master`.
   - If it is, call `EnterWorktree` with the full path of `.claude/worktrees/road-reach`.

   Then `git rev-parse --show-toplevel` ends with `road-reach`, `git branch --show-current` is
   `worktree-road-reach`, and `plans/road_reach/build_package/workflow.md` is there. If not, stop.
2. **If `state/reports.md` has a report,** the goal was started again. Run `stop.sh` first, and stop the servers of
   [S7](#standing-checks) if they still run. Read, in the order of `state/README.md`: `open_items.md`, `lessons.md`,
   `decisions.md`, `git log --oneline -5`, the tracker and the last report. Print `decisions.md`. If the owner added
   something to the goal line, write it into `decisions.md` first. Changed files in `git status` are this run's
   unfinished round: keep them, print them, and go on with them.
3. **The push lock holds.** `git push --dry-run origin HEAD:refs/heads/not-allowed` prints "REFUSED". If not,
   stop.
4. **Everything the run needs is there.**
   `wsl.exe -d Ubuntu -- bash -c 'test -x ~/.local/bin/mongod && test -x ~/.venvs/sesa/bin/python && test -x /usr/bin/python3 && echo ready'`
   prints "ready", `node --version` works, and `gh auth status` says logged in. Port 27138 is free, or it's this
   run's MongoDB. WSL has at least 6 GB of memory "available" in `free -g`, and the disk C: at least 10 GB free in
   `df -h /mnt/c`, since WSL's own disk is a file there. If not, stop.
5. **It still works.** If the goal was started again: `db.sh`, `up.sh`, `tests.sh` with the folders that the last
   round changed, and `npm test` in `frontend/`. Something may have changed between sessions, such as the main
   folder's packages. The results go into the report of the turn's round, and the database stays up if the round
   needs it. If a check fails, finding why comes before the next round.
6. **Go on.** Without `state/tracker.md`, start with phase 0. Otherwise with the first round that isn't ticked, and
   the turns go on counting from the tracker's line "Turns".

## The loop

Every round has these six steps. That's the cycle of review, implement, test, correct, and further review, and it
goes on until the phase does what its file says.

| Step | What happens |
| --- | --- |
| 1. **Review** | Read the phase file again. Look at the code, the data and the checks as they are now. From round 2 on, start with what the last round found. Write down what this round has to reach |
| 2. **Implement** | The smallest change that does it: the phase's tasks in round 1, the findings after that. With its tests |
| 3. **Test** | The checks that the round names, and every standing check that the change could affect |
| 4. **Correct** | Fix what failed, and test again what the fix touched |
| 5. **Further review** | Compare the result with the phase file, line by line, and read the whole diff of the phase. In a round marked "independent", S4 does this, and in a phase with numbers S5 as well. List every finding as important or minor |
| 6. **Decide** | If something important is open: another round. Add its box to the tracker before the turn ends, such as `- [ ] Round 4: the box of Kings`. If not, and the phase has had its minimum of rounds, it's done |

**Important** means: a check fails. A number is outside its range, and the reason wasn't found. Data is lost: an
area, a site, a field, or what people added themselves. A task isn't done, or done in another way than the phase
says. A test was loosened, or its expected numbers are typed in. Something that records people is in the repo.
There's a way to reach the live site, its database or `.env`. One of the project's rules is broken: DRY, KISS, YAGNI,
or how tests and files are made. Everything else is minor. A minor finding may stay open only if the report says why.

**Rules for rounds**

- Each phase file says its minimum of rounds, 2 or 3. The most is 6, unless `decisions.md` allows more.
  If something important is still open after the last round allowed, stop.
- **Rounds aren't tries.** If the same check still fails after three different fixes, stop, in whatever round it is.
- **One round per turn,** except a round with long steps, which may take several. Every turn ends with a report. If
  the round goes on in the next turn, the report says what's done and what's left.
- **Nothing runs at the end of a turn.** `stop.sh` runs before the report in every turn that started the database,
  the servers of S7 are stopped, and every other command and subagent of the turn has ended before the report. The
  goal isn't checked while something still runs.
- **A phase's start.** When a phase starts, write the commit that it starts at after its box in the tracker, such as
  `(from 3f2a1bc)`. S4 and S6 compare with it.
- **Commits.** Every round that changed something in git ends with a commit, once its checks pass. One line, plain
  English, and no co-author or attribution line. `git add` with the names of the files, never `-A` or `.`. Use git on
  Windows, in the Bash tool. If nothing changed, the report says so. The phase files suggest messages. A change to code
  brings the wiki up to date, as the main folder's `CLAUDE.md` says: `python wiki/check.py`, then the code's commit,
  then the wiki's, with `checked` set to the code's commit.
- **The state.** At the end of every turn, once its report is written into `reports.md` and before it's printed: add
  the round's row to `history.md` when the round ends, bring `open_items.md` up to date, add to `lessons.md` what a
  new trap taught, and commit `state/` on its own, with a message that starts with `Record`, such as
  `Record phase 4, round 1`. Then push, and print the report, whose last line is the turn's "Goal:" line. So
  `git status` is clean between turns. What goes into `state/` follows the rules of the repo: no phone number, no
  email address, and no path outside the worktree.
- **Pushes.** `git push origin worktree-road-reach`, at the end of every turn, with the state.
- **The tracker** is `state/tracker.md`. Tick a round when its report is written, and a task or check when it's done
  and has passed. Boxes are only ticked or added, and a phase's box gets its start commit: none is reworded or taken
  out. The line "Turns" goes up by one at the start of every turn.
- **The reports** go word for word to the end of `state/reports.md`, and are then printed. The final report is put
  together from that file, never from memory.
- **"Once"** behind a check means that the final run-through doesn't repeat it: it has to be done at build time, or
  downloads, or is a review.

## Standing checks

The phases use them by these names.

| Name | What | Passes when |
| --- | --- | --- |
| **S1** API tests | `wsl.exe -d Ubuntu -- bash tmp/tools/tests.sh`, all of them. Within a round, `tests.sh` with the folders that the change touches is enough, such as `tests.sh access roads` | It exits with 0. The report has the number of tests that passed. With all of them, it's not lower than at the start (C0.4), unless the phase removed tests on purpose and the report names them |
| **S2** Frontend | In `frontend/`, with `npm --prefix frontend`: `run lint`, `test`, `run build` | All three exit with 0. At the end of every phase that changed something in git: some frontend tests read files of the backend, listed below |
| **S3** Data | `wsl.exe -d Ubuntu -- bash tmp/tools/py.sh -m data.state_checks NY`, and `CT` once it has its road file | Every check passes for the states named, but those that fail by [the data plan's own record](../../usa_data/states.md), as they do on `master` today: the same ones, no others |
| **S4** Independent review of the code | A new subagent with the first prompt below. The skill `code-review` reviews a commit, not a phase, so it isn't used | No important finding |
| **S5** Independent review of the numbers | A new subagent with the second prompt below | Its numbers and the run's agree within the ranges of the phase |
| **S6** Clean | `bash tmp/tools/clean.sh <the phase's start>`, in the Bash tool | Only the phase's own files and `state/` have changed, and it finds no email address, no phone number and no Google key in what the phase added |
| **S7** The pages | `api.sh` in the background, then the frontend on port 5238 with `VITE_API_URL=http://127.0.0.1:8138`, in the background too. Chrome at 390 and 1440 px wide, the pages that the phase names, a picture of each in `tmp/shots/`. Then both servers are stopped by their process IDs | Each picture shows what the phase asks, nothing overlaps or is cut off, and the numbers are the API's |

**What frontend tests read from the backend.** `README.md`, `ARCHITECTURE.md`, the READMEs of `vaccination_sites` and
`candidate_sites`, `data/bkup/demo.json`, `security/accounts.py`, and the constants `MAX_CAMPAIGNS`, `MAX_UNITS`,
`MAX_OWN_SITES`, `LOGIN_SECONDS` and `DEFAULT_CAPACITY`. From phase 5 on also `roads/README.md`, and `MAX_ROAD_KM` in
`access/validation.py`. Keep those names, the sentence in `ARCHITECTURE.md` about the share that the optimizer always
reaches, and the FEMA link in the README of `candidate_sites`. The page "Data and limits", its test, the README's line
of the roads and `roads/README.md`'s source and date change together, in phase 5.

## The tools

Phase 0 copies them from [tools](tools) to `tmp/tools`, without the Windows line ends, which bash refuses. They were
tried on 2026-12-21, in a worktree, from start to finish. From then on, `tmp/tools` is the run's own: a tool fixed
there is fixed there, and phase 0's copy never runs again.

| Tool | What it does | How |
| --- | --- | --- |
| `w.sh` | The names: the run, W, and port 27138 | The others read it |
| `settings.sh` | Stops at the wrong folder or database. Sets `MONGO_URI` to port 27138, `CLOUD_MONGO=1`, `FLASK_SKIP_DOTENV=1`, and `PYTHONPATH` to the worktree and `tmp/tools` | The others read it |
| `sitecustomize.py` | Loaded by every Python of the run: takes the main folder off `sys.path`, and makes port 27138 pymongo's default, since the tests of `data/db_connect.py` connect without an address | Through `settings.sh` |
| `db.sh` | This run's MongoDB, with its files in W | `wsl.exe -d Ubuntu -- bash tmp/tools/db.sh`, with `run_in_background`, at the start of a turn that needs a database |
| `up.sh` | Waits until it takes connections, and checks that the one listening is this run's | Right after `db.sh` |
| `stop.sh` | Shuts it down. Its files stay | The last command of every turn that started it |
| `wrong.sh` | Proves that `settings.sh` refuses port 27017 | Phase 0 |
| `tests.sh` | `make all_tests` in this run's database, where it uses `seDB_test`. With folders, only their tests | S1 |
| `load.sh` | `make load_data` in this run's database, after checking the address | Most phases |
| `py.sh` | Python with these settings | `bash tmp/tools/py.sh tmp/tools/county_numbers.py 36007` |
| `engine.sh` | Makes the engine's own Python in W, with the packages of `requirements-dev.txt` and `roads/requirements.txt`, so its tests run there too | Phase 1, once `roads/requirements.txt` is there, and again after it changes |
| `road_py.sh` | The engine's Python with these settings | `bash tmp/tools/road_py.sh -m pytest roads/tests` |
| `get.sh` | Downloads the region into `W/cache/us-northeast.osm.pbf`, going on where it stopped, then checks its `.md5`. Exit 3 means not done yet | `bash tmp/tools/get.sh <the address with the date in its name>`, again until it says "done" |
| `build.sh` | The build step with this run's cache and region, its output into `W/build.log` | `bash tmp/tools/build.sh NY`, with `run_in_background` |
| `google.sh` | Puts `GOOGLE_MAPS_API_KEY` of the main folder's `.env` into the environment, and nothing else of that file, without printing it. Only `api.sh` and `google_py.sh` read it, never `tests.sh` | Through those two |
| `google_py.sh` | Python with these settings and the Google key, for a try of routes and sites by road | `bash tmp/tools/google_py.sh tmp/tools/pilot.py 36007` |
| `api.sh` | The API on port 8138, with this run's database and the Google key, so its routes and the sites saved through it are by road | S7, in the background |
| `county_numbers.py` | For each county: areas, candidate sites, and the sample plan with its seconds. One line of JSON each | `py.sh tmp/tools/county_numbers.py 36007`, `--state NY`, `--counts` |
| `pilot.py` | A campaign through the API from start to finish, and deleted again. It stops in any other database. Phase 6 gives it `--own-site` | Phases 6 and 7 |
| `clean.sh` | S6 | In the Bash tool, not in WSL |
| `tracker.mjs` | The boxes of the tracker, read from the phase files | Phase 0 |

WSL tools run from the worktree's top folder, through the Bash tool, like the first column above. Paths that start
with `/mnt/` need `export MSYS_NO_PATHCONV=1` first.

## Long steps

A command may take up to 10 minutes: give the Bash tool a `timeout` of 600000. These take longer:

| Step | How |
| --- | --- |
| Downloading the region, 1.8 GB, 13 minutes while planning | `get.sh`, again until it says "done". It stops by itself after 9 minutes. Its address is the one with the date in its name, which `north-america/us-northeast-latest.osm.pbf` leads to, so a new day's file can't mix with the old one |
| The build step: the region's roads the first time, 8 minutes, a state's box, 6 minutes, then its counties, about 2 hours for New York | `build.sh`, with `run_in_background`. The turn waits for its notice, and runs nothing on W's cache meanwhile. A build that broke off goes on with the next county that has no rows yet |
| The servers of S7 | With `run_in_background`, stopped by their process IDs before the turn's report |

The sources are free and shared, so the run uses them with care:

| Source | At most |
| --- | --- |
| Geofabrik | One region's file for the whole run, the Northeast, with its `.md5`. A download that stopped goes on where it was, never from the start |
| PyPI | The packages of `requirements-dev.txt` and `roads/requirements.txt`, with `engine.sh` |
| openstreetmap.org, in Chrome | To look at a place on its map, for the checks R7 to R9: at most 60 places in all |
| Google's Routes API, with the key in `.env` | At most 40 requests in the whole run, of the key's 100 a day. Each route shown with the key is one request for each of its units, and a site saved with a new point one, rarely two. `open_items.md` counts them |
| Google's Geocoding API, with the same key | At most 20 requests in the whole run, of its own 100 a day: one for each site saved with a new address. `open_items.md` counts them |

## Traps known from the last build

The build of the whole country's data ran the same way, and wrote these down in
`plans/usa_data/build_package/state/lessons.md`. The ones that hold here too:

- A `cd` into another folder in the Bash tool moves the whole session there. Use paths from the worktree's top, a
  subshell, or `npm --prefix frontend`. Download with `-o <path>` from the top.
- `EnterWorktree` with a relative path fails when the session already stands in the worktree. Give the full path.
- Git Bash rewrites arguments that start with `/` before WSL sees them: `export MSYS_NO_PATHCONV=1` for `/mnt/` paths
  and `/usr/bin/time`.
- Inside `wsl.exe -d Ubuntu -- bash -c '...'`, `$` and quotes break easily. Put more than one WSL command into a script
  under `tmp/`, and run it with `bash tmp/<script>.sh`.
- `clean.sh` runs in the Bash tool, and `python wiki/check.py` in PowerShell: WSL's git can't read the worktree.
- Some files have Windows line ends, and `sed -i` rewrites them. Edit with the Edit tool, and check
  `git ls-files --eol` before a commit.
- `git rm` stages the removal at once. Delete with `rm`, and name the path in the `git add` of its commit.
- One frontend test file: `npm --prefix frontend test -- <file>`. `npm --prefix frontend exec -- vitest` leaves caches
  at the worktree's top, and its tests read the docs from the wrong folder.
- Stopping a background Vite leaves its node process on the port. Find the process on the port, check its command
  line, and stop that process ID.
- Chrome's screenshot tool reads a relative path from the main folder: give the full path into the worktree's
  `tmp/shots/`. Its window stays at least 485 px wide, so for 390 px emulate the viewport.
- The wiki tracks the packages' READMEs too. Run `wiki/check.py` and commit the wiki before S4 starts, since S4 reads
  the whole diff.
- Start S4 only after S1 has passed, in the background, and change no file it reads meanwhile. It can take 10 minutes.
- An S1 that's stopped before its end leaves its fixtures' records in `seDB_test`. Run S1 again before looking for a
  bug.
- Undo a break made on purpose with `git checkout` only once the fix it tries is committed.
- Two reviewers may ask for opposite things. The words of this workflow decide, and the report says why.

## Independent reviews

A reviewer is a new subagent that knows only what its prompt gives it. It reads, and it may write only in
`tmp/review/<phase>`. It changes nothing in the repo, starts no server, uses no database, and opens nothing in the
main folder.

**S4:**

```text
You review a change in the repo at <the worktree's path>, on the branch worktree-road-reach. First read
plans/road_reach/build_package/phases/<the phase file>. Then read `git diff <the phase's start>` and the new files that
`git status` lists, but for plans/road_reach/build_package/state/, the run's own record. Look for bugs, for anything
that does more or less than the phase asks, and for anything that breaks the project's rules: the smallest change that
does what was asked, in the style of the code around it. Something that two files have to agree on stands in one
place, as a named constant. No options, layers or helpers for later. A test says what the app should do, its expected
values come from a real source (the files in raw_data and built_data, the database, or a constant) and are never typed
in, and no test is loosened. Files in raw_data stay as downloaded. Nothing that records people: no phone numbers or
email addresses. Code runs on Python 3.13. Only read: change no file, run no make, flask, npm or python command and no
git command that changes anything, start no server, use no database, and open nothing in the main folder. Answer with
a list. For each finding: important or minor, the file and line, and why.
```

**S5:**

```text
You check the numbers of a build in the repo at <the worktree's path>. You may write only in tmp/review/<phase>. Read
plans/road_reach/build_package/phases/<the phase file>, its checks, and these files: <the files>. Write your own small
Python script, with the standard library only, that works out <the numbers> from those files. Don't read the code in
the repo that makes them: your numbers have to come about another way. Run it with
`wsl.exe -d Ubuntu -- bash tmp/tools/py.sh tmp/review/<phase>/<script>.py` from the worktree's top folder. Use no
database and nothing from the internet. Answer with a table: each number, yours, the run's (<the run's numbers>), the
range that the phase allows, and whether they agree.
```

## The report of a round

A round without a report doesn't count.

```text
Phase 2, round 1: It works. Turn 9
Reached: ...                        what this round had to reach
Changed: ...                        files, and what
| Check | How | Real output | Passed |
Found: ...                          each finding, important or minor, and how it was fixed. If nothing: what was looked at
Tests changed: ...                  old and new, with the reason
Commit: <hash> <message>            or: nothing changed in git
Pushed: at the end of the turn, with the state
Database: stopped, port 27138 free. Servers: none
Next: phase 2, round 2
Goal: not met yet. Left: ...        the phases and rounds still to do
```

## Rules that always hold

- Work only in the worktree. Change nothing in the main folder, except `COMPLETION_TASKS.md` at the very end. The
  caches that `npm` writes into `frontend/node_modules`, which is the main folder's through a junction, don't count.
- Run Python, `make` and the API's tests only through the tools in `tmp/tools`. The project's usual command for the
  API's tests uses the owner's MongoDB on port 27017.
- Never open `.env`, but through `google.sh`, which reads only `GOOGLE_MAPS_API_KEY`. Never print the key, and never
  write it into a file, a report, a commit or the state. Never set `MONGO_URI` to anything but port 27138. The tools
  refuse anything else.
- Never load data into the live database. Never sign up, log in or write on the live site.
- Never use the Vercel, Cloudflare or MongoDB Atlas tools.
- Packages go only into the engine's own Python in W, with `engine.sh`. Never into the project's venv, never
  `npm install` or `npm ci`, and nothing into the system. The app's code runs on Python 3.13, the version of CI, though
  WSL has 3.14. Only the build step may import the engine's packages, and it calls the engine's tools as
  `python -m osrm <tool>` with its own Python, `sys.executable`.
- Download only what [sources.md](../sources.md) names, with the limits above.
- Nothing that records people goes into the repo: no phone numbers and no email addresses.
- Files in `raw_data/` stay exactly as downloaded. What's made goes into `built_data/`, with the code that makes it.
- `areas/states_on.txt` says only `NY` in every commit. Connecticut is turned on only in the run's own database, and
  put back before the turn ends.
- Tests follow the project's rules: expected values come from a real source, and a test is never loosened to make it
  pass.
- Never report a check that wasn't run, and always print its real output.
- Never merge the pull request, and never push anything but `worktree-road-reach`.

## When to stop

Stop, shut down what the run started, and print what was tried and what's left, in a message that starts with
"Goal: stopped, it can't be met in this run", when:

- the same check still fails after three different fixes
- a phase still has an important finding after six rounds
- something that "Start of a run" needs is missing
- a source that a phase needs is gone or refuses, and no replacement that [sources.md](../sources.md) or this file
  names works
- a county's box still runs out of memory once its areas are split in two, as phase 2 says
- the turns that the goal allows are used up: 75

## The end of the run

Phase 9 ends the run, in this order:

1. In the worktree: tick everything in `state/tracker.md` that has passed, also phase 9's last round and C9.6 to C9.9,
   which come next. Write that round's report into `state/reports.md`, with "C9.6 to C9.9: in the final report", add
   its row to `history.md`, bring `open_items.md` up to date, then commit and push `state/`. That's the branch's last
   commit.
2. Still in the worktree: C9.6 to C9.8, on that commit. Git is clean and pushed, the pull request's checks have
   passed, the database and the servers are stopped, and W is deleted by its full path (`rm -r ~/.cache/road-reach`
   in WSL). If deleting is refused, the report says so. If one of them fails, untick it, fix it, and go on: the run
   isn't at its end.
3. `ExitWorktree`, with the action `keep`.
4. `COMPLETION_TASKS.md` in the main folder: the line "Last updated", the summary's row 16 as
   `| 16 | Road distances for reach | You | <status> | 0 |` and its total, and all of `state/tracker.md` as item 16.
   Each replaces what's there now. Read the file right before: other sessions write into it too.
5. C9.9: item 16 has the same boxes as `.claude/worktrees/road-reach/plans/road_reach/build_package/state/tracker.md`,
   all of them ticked. Print the counts of ticked and open boxes in both.
6. The final report, which changes nothing in git:

```text
Goal: met. Road distances for reach, final report
Tracker: all of state/tracker.md, as it's ticked
| Phase | Rounds, at least | Rounds done | What the last further review found |
| Check | How | Real output | Last run (turn, commit) | Passed |          one row for each check of every phase
Pull request: <link>. Its checks: <name>: <result>, for each
Item 16: the counts of C9.9
Left for the owner: plans/road_reach/build_package/handoff.md, "After the run"
```
