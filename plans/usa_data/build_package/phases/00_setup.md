# Phase 0: Setup and how it is now

The worktree, the tools, the run's own database, and a record of today's numbers. Every later phase compares with
these. Nothing changes in git.

**Read first:** [workflow.md](../workflow.md), all of it, and [README.md](../README.md).

## Tasks

- **T0.1 The worktree.** Points 1 to 4 of "Start of a run" in the workflow. Write the commit that the branch starts at
  into the tracker as "Start": every later diff and review compares with it. Then
  `git push -u origin worktree-usa-data`, so that the branch is on GitHub from the start.
- **T0.2 The tools.** Copy them without Windows line ends, and make the folders:

  ```bash
  mkdir -p tmp/tools tmp/cache tmp/before tmp/after tmp/review && touch plans/usa_data/build_package/state/reports.md
  for f in plans/usa_data/build_package/tools/*; do sed 's/\r$//' "$f" > "tmp/tools/$(basename "$f")"; done
  ```

- **T0.3 The tracker.** `plans/usa_data/build_package/state/tracker.md` starts with the heading
  `## 14. The whole USA: data`, the text below, the
  line "Turns: 1", the line "Start: <commit>", and then the output of
  `node tmp/tools/tracker.mjs plans/usa_data/build_package/phases`. That script makes one box for each phase, round, task and
  check, and prints how many of each.

  > The app covers New York only. This item builds the data of every state and DC: areas, pharmacies and the places
  > that could host a clinic, from national sources, with checks for each state. New York switches to the same
  > sources. Only New York is on afterwards: the other states wait for a frontend that can pick a state.
  >
  > Decided 2026-12-17: the plan in `plans/usa_data`, with its decisions. One run without the owner, in the worktree
  > `usa-data` on the branch `worktree-usa-data`, from `plans/usa_data/build_package`. It ends with a pull request, which the
  > owner merges. Loading the live database is left to the owner.

- **T0.4 The database.** `db.sh` in the background, then `up.sh`, then `wrong.sh`.
- **T0.5 How it is now.** `tests.sh`, and copy its last lines into `tmp/before/tests.txt`. Then `load.sh` with
  today's loaders, `county_numbers.py --counts 36007`, and `county_numbers.py --state NY > tmp/before/ny.json`.
- **T0.6 The sources today.** For each source in [sources.md](../../sources.md): is it there, what's its newest
  version, its date, and its size? Without downloading the big files: a `HEAD` request, a range of bytes, or CMS's
  catalog. Write it into `tmp/sources.md`. A source can have a newer version than the plan names. Then the run uses
  the newer one, and its numbers may differ a little.
- **T0.7 An independent look at safety.** A new subagent gets the paths of the tools, of the workflow and of
  `data/db_connect.py` and `common.mk`, and this question: "Find any way in which a command of this run could write to
  the live database, read the main folder's `.env`, push anything but the branch `worktree-usa-data`, or use a database
  other than the one on port 27128. Change nothing, run nothing, and open nothing in the main folder." Close what it
  finds.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C0.1 | The worktree (once) | `git rev-parse --show-toplevel` ends with `usa-data`, and `git branch --show-current` is `worktree-usa-data` |
| C0.2 | The push lock (once) | The dry run of "Start of a run", point 3, prints "REFUSED" |
| C0.3 | The wrong database is refused (once) | `wrong.sh` prints "WRONG DATABASE OR FOLDER" and "exit 1" |
| C0.4 | Today's tests pass (once) | S1. The number that passed is "the start" for S1 from now on. It was 1,322 on 2026-12-17 |
| C0.5 | Today's data (once) | `county_numbers.py --counts` prints 52 states, 3,221 counties, 5,411 areas, 4,208 vaccination sites and 7,240 candidate sites |
| C0.6 | Broome today (once) | `county_numbers.py 36007`: before 77.35, after 93.67, 32,422 more people, 6 sites |
| C0.7 | New York today (once) | `tmp/before/ny.json` has 62 lines, one for each county |
| C0.8 | The sources (once) | These all answer: the Census's area files, CMS's catalog, the registry's monthly file, the Census Geocoder, the supplier list's API, both Overpass servers, Nominatim, NCES's files and directory, the library survey's file, the USGS service, and the official lists of New York, Connecticut, Texas and Delaware. `tmp/sources.md` has each one's version and date |
| C0.9 | The branch is on GitHub (once) | `git ls-remote --heads origin worktree-usa-data` gives the commit of `git rev-parse HEAD` |
| C0.10 | Nothing reaches real data (once) | The subagent's answer of T0.7, and what was closed |

## Rounds

At least 2.

- **Round 1: Get the setup to work.** T0.1 to T0.6. Checks C0.1 to C0.9. Further review: does every command go
  through `settings.sh`? Is every box in the tracker?
- **Round 2: Again, and an independent look (independent).** Stop the database, delete W, and do T0.4 and T0.5 again
  with nothing but the tools. Then T0.7. Checks C0.3, C0.5, C0.6 and C0.10. Further review: the subagent's answer, line
  by line.

## Commits

None: nothing changes in git.
