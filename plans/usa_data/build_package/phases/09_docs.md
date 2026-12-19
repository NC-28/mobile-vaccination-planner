# Phase 9: Docs

Everything that describes the data says what it is now. The rows of the page "Data and limits" changed in phases 4
and 5 already.

**Read first:** "Docs to bring up to date afterwards" in [backend_changes.md](../../backend_changes.md).

## Tasks

- **T9.1 README.md.** "What it covers": New York with its new numbers, and that the data of the other states is built
  and checked, but not on yet. "Data sources". How to load the data, and `make check_data`.
- **T9.2 ARCHITECTURE.md.** The table of data sources, the decisions and the limits. Keep the Permissions table and the
  lifecycle diagram word for word: tests read them.
- **T9.3 docs/data/geospatial_design.md.** Scope, sources, loading with the build steps and `built_data/`, and the
  checks.
- **T9.4 The READMEs of the packages.** `areas`, `vaccination_sites` and `candidate_sites`: each file's source,
  version and date, and for each built file how it's made and why it isn't kept as downloaded.
- **T9.5 The plan.** In `plans/usa_data/README.md`, the status: built on <date>, on the branch `worktree-usa-data`.
  In `rollout.md`, tick only what this build did, and say in a few words what it left and why, as the package's
  README lists it.
- **T9.6 Nothing outdated.** `git grep` outside `plans/` for "4,208", "7,240", "4,391", "762 libraries",
  "332 colleges", "Medicaid", "Education Department", "22 of them", "nysed" and "medicaid_pharmacies". Every hit is
  either correct today, or changed.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C9.1 | The site | S2 |
| C9.2 | Tests | S1 |
| C9.3 | Nothing outdated | The search of T9.6 finds nothing that's wrong |
| C9.4 | Links | Every link in a changed doc leads to a file or heading that exists |
| C9.5 | True to the data | Every number in the changed docs and on the page is the one that `county_numbers.py --counts` and the files give |
| C9.6 | Independent review (once) | S4, also of the words: plain English, short sentences, no em dashes, no names, and nothing about a class, a team or how the text was written |

## Rounds

At least 2.

- **Round 1: It works.** T9.1 to T9.6. Checks C9.1 to C9.5.
- **Round 2: A second look (independent).** S4. Checks C9.1, C9.3 to C9.6.

## Commits

`Describe the data of the whole country in the docs`.
