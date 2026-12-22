# Phase 8: Docs

Everything that describes distances says what they are now. The pages changed in phases 5 and 6 already.

**Read first:** "Docs to bring up to date afterwards" in [backend_changes.md](../../backend_changes.md), and the Wiki
section of the main folder's `CLAUDE.md`.

## Tasks

- **T8.1 README.md.** What the app measures, the limits ("Distances are straight lines" goes, but for routes and own
  sites when Google can't answer), how the road km are built and loaded, that routes and own sites come from Google's
  Routes and Geocoding APIs with the demo key, that a site is added by its address, and the roads among the data
  sources, whose line phase 5 wrote. The
  sample's numbers in the text, such as "from 77.35% to 93.67%", become those of the sample by road. Its four pictures
  in `docs/images/` show the sample's numbers too: take them again from the run's own site, as S7 does, with the
  sample loaded and optimized as in T5.5, the same part of the same page as today's, 1476 pixels wide, in the same
  format. Their descriptions in the README say what's in them now.
- **T8.2 ARCHITECTURE.md.** "From access to a plan", the data, the decisions and the limits. Keep the Permissions
  table and the lifecycle diagram word for word: tests read them.
- **T8.3 docs/.** `access_model.md`, `access_contract.md`, `access_algorithm.md`, `routing.md` and
  `data/geospatial_design.md`, as backend_changes.md lists them.
- **T8.4 roads/README.md.** Besides the roads' source, address and date, which phase 5 wrote: the engine and its
  version, how the file is built, how long New York took, and the checks.
- **T8.5 The wiki.** The pages were brought up to date with each round's code. Read them all once more against the
  code as it is now, `wiki/packages/roads.md` first, and every page that `python wiki/check.py` lists as behind,
  against `git diff <checked> -- <sources>`, as `CLAUDE.md` says. In `wiki/README.md`, the road plan's line says it's
  built.
- **T8.6 The plan.** In `plans/road_reach/README.md`, the status: built on <date>, on the branch
  `worktree-road-reach`, and the "In numbers" as measured. In `rollout.md`, tick what this build did, and say in a few
  words what it left and why.
- **T8.7 Nothing outdated.** `git grep -n` outside `plans/` for "straight line", "straight-line", "great-circle",
  "haversine", "in range" and "20037". Every hit is either right today, or changed. Today's hits about routes and own
  sites become "by road, or a straight line when Google can't answer".

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C8.1 | The site | S2 |
| C8.2 | Tests | S1 |
| C8.3 | Nothing outdated | The search of T8.7 finds nothing that's wrong |
| C8.4 | Links | Every link in a changed doc leads to a file or heading that exists |
| C8.5 | True to the data | Every number in the changed docs, in the README's pictures and in their descriptions is the one that the files, `county_numbers.py`, the sample or the build gave |
| C8.6 | The wiki | `python wiki/check.py`, in PowerShell: no error, and no page behind |
| C8.7 | Independent review (once) | S4, also of the words: plain English, short sentences, no em dashes, no names, and nothing about a class, a team or how the text was written |

## Rounds

At least 2.

- **Round 1: It works.** T8.1 to T8.7. Checks C8.1 to C8.6.
- **Round 2: A second look (independent).** S4. Checks C8.1, C8.3 to C8.7.

## Commits

`Describe road distances in the docs`, then the wiki's own commit.
