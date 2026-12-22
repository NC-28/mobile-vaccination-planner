# Phase 0: Setup and how it is now

The worktree, the tools, the run's own database, and a record of today's numbers, which every later phase compares
with. Nothing changes in git.

**Read first:** [workflow.md](../workflow.md), all of it, and [README.md](../README.md).

## Tasks

- **T0.1 The worktree.** Points 1 to 4 of "Start of a run" in the workflow. Write the commit that the branch starts at
  into the tracker as "Start": every later diff and review compares with it. Then
  `git push -u origin worktree-road-reach`, so that the branch is on GitHub from the start.
- **T0.2 The tools.** Copy them without Windows line ends, and make the folders:

  ```bash
  mkdir -p tmp/tools tmp/before tmp/after tmp/review tmp/shots && touch plans/road_reach/build_package/state/reports.md
  for f in plans/road_reach/build_package/tools/*; do sed 's/\r$//' "$f" > "tmp/tools/$(basename "$f")"; done
  ```

- **T0.3 The tracker.** `plans/road_reach/build_package/state/tracker.md` starts with the heading
  `## 16. Road distances for reach`, the text below, the line "Turns: 1", the line "Start: <commit>", and then the
  output of `node tmp/tools/tracker.mjs plans/road_reach/build_package/phases`. That script makes one box for each
  phase, round, task and check, and prints how many of each.

  > The app measures every distance as a straight line. This item measures reach by road: who has a vaccination site
  > within the radius, and whom a clinic would reach, with road km made from OpenStreetMap's roads by the open
  > routing engine OSRM, ahead of time. A unit's route is measured by road too, with Google's Routes API and the demo
  > key, or in straight lines when Google can't answer. A site that someone adds is found by its address and measured
  > by road with Google when it's saved. New York is built and loaded, and Connecticut is the pilot.
  >
  > Decided 2026-12-21: the plan in `plans/road_reach`, with its decisions. One run without the owner, in the worktree
  > `road-reach` on the branch `worktree-road-reach`, from `plans/road_reach/build_package`. It ends with a pull request,
  > which the owner merges. Loading the live database is left to the owner.

- **T0.4 The database.** `db.sh` in the background, then `up.sh`, then `wrong.sh`.
- **T0.5 How it is now.** `tests.sh`, and copy its last lines into `tmp/before/tests.txt`. Then `load.sh`,
  `county_numbers.py --counts`, `county_numbers.py 36007`, and `county_numbers.py --state NY > tmp/before/ny.json`.
  And `py.sh -m data.state_checks NY CT > tmp/before/checks.txt`: which checks fail today, and why, as
  [the data plan's states.md](../../../usa_data/states.md) records them.
- **T0.6 The sources today.** Without downloading anything big: the address that Geofabrik's
  `north-america/us-northeast-latest.osm.pbf` leads to, its size and date, and its `.md5`. On PyPI, the JSON of
  `osrm-bindings` 26.10.0 and `osmium` 4.4.0, and their newest versions. Into `tmp/sources.md`. If a newer version is
  out, the run still uses the one in [sources.md](../../sources.md): a new engine is a refresh of its own. And the
  Google key: `google_py.sh` with a few lines of Python that ask Google's Routes API for one route of two points in
  Broome, as [routes.md](../../routes.md) shows, and its Geocoding API for "38 Hawley St, Broome County, NY", as
  [own_sites.md](../../own_sites.md) shows. They print only each answer's status, the legs, and the granularity and
  county of the address found. That's the run's first request of its 40 to the Routes API, and of its 20 to the
  Geocoding API.
- **T0.7 An independent look at safety.** A new subagent gets the paths of the tools, of the workflow and of
  `data/db_connect.py` and `common.mk`, and this question: "Find any way in which a command of this run could write to
  the live database, read anything of the main folder's `.env` but `GOOGLE_MAPS_API_KEY`, print that key or write it
  anywhere, push anything but the branch `worktree-road-reach`, use a database other than the one on port 27138, or
  install a package anywhere but the engine's own Python in `~/.cache/road-reach/engine`. Change nothing, run
  nothing, and open nothing in the main folder." Close what it finds.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C0.1 | The worktree (once) | `git rev-parse --show-toplevel` ends with `road-reach`, and `git branch --show-current` is `worktree-road-reach` |
| C0.2 | The push lock (once) | The dry run of "Start of a run", point 3, prints "REFUSED" |
| C0.3 | The wrong database is refused (once) | `wrong.sh` prints "WRONG DATABASE OR FOLDER" and "exit 1" |
| C0.4 | Today's tests pass (once) | S1. The number that passed is "the start" for S1 from now on |
| C0.5 | Today's data (once) | `county_numbers.py --counts` prints 52 states, 3,221 counties, 5,411 areas, 56,061 vaccination sites and 151,463 candidate sites |
| C0.6 | Broome today (once) | `county_numbers.py 36007`: before 77.35, after 93.67, 32,422 more people, 6 sites |
| C0.7 | New York today (once) | `tmp/before/ny.json` has 62 lines, one for each county |
| C0.8 | The sources (once) | Geofabrik's Northeast and its `.md5` answer, and both packages are on PyPI at their versions. `tmp/sources.md` has each one's version, date and size. Google's Routes API answers the key with 200 and one leg, its Geocoding API with 200 and a result in Broome County, and nothing printed shows the key |
| C0.9 | The branch is on GitHub (once) | `git ls-remote --heads origin worktree-road-reach` gives the commit of `git rev-parse HEAD` |
| C0.10 | Nothing reaches real data (once) | The subagent's answer of T0.7, and what was closed |
| C0.11 | Today's data checks (once) | `tmp/before/checks.txt` names every check that fails for New York and Connecticut, each one recorded in the data plan's `states.md` |

## Rounds

At least 2.

- **Round 1: Get the setup to work.** T0.1 to T0.6. Checks C0.1 to C0.9 and C0.11. Further review: does every command
  go through `settings.sh`? Is every box in the tracker?
- **Round 2: Again, and an independent look (independent).** Stop the database, delete `W/db`, and do T0.4 and T0.5
  again with nothing but the tools. Then T0.7. Checks C0.3, C0.5, C0.6 and C0.10. Further review: the subagent's
  answer, line by line.

## Commits

None: nothing changes in git.
