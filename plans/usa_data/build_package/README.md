# The whole USA: build package

Everything that a `/goal` run needs to build the [data plan](../README.md) without the owner. One run carries it out
in a worktree of its own, on the branch `worktree-usa-data`, and ends with a pull request. The owner merges it, and
then loads the live database.

**Status:** prepared on 2026-12-18. Nothing is built yet.

## How to use it

1. Merge the pull request that adds this folder. The run makes its worktree from `master`, so the package has to be
   there.
2. Read [handoff.md](handoff.md), "Before the run".
3. In a new session, open [goal.md](goal.md), copy all of it, and paste it. The whole file is the goal, and it starts
   with `/goal`.

## How a goal works

- `/goal` sets a condition, and the session keeps working until a separate checker finds it met. The checker looks
  after every turn, and it only sees the conversation: it can't read files or run commands. That's why the run prints
  each check with its real output, and ends with a final report.
- The condition is the text after `/goal`, word for word, at most 4,000 characters. A path isn't opened: with
  `/goal plans/usa_data/build_package/goal.md`, the path itself would be the goal, and the checker would have nothing
  to judge. That's why goal.md holds the goal text and nothing else, and you paste all of it. The text names the
  files that the run reads first.
- Pasted again, goal.md goes on where the run stopped: the run starts with the first round that isn't ticked.
- The text approves commits and pushes on the run's branch, one pull request, and the downloads of the data plan.
  It doesn't approve loading the live database: that's for the owner, after the merge ([handoff.md](handoff.md)).

## What's in it

| File | What's in it | Who reads it |
| --- | --- | --- |
| [goal.md](goal.md) | The goal: the whole file is the text to paste, starting with `/goal` | The owner, once |
| [handoff.md](handoff.md) | What the owner does before, during and after the run | The owner |
| [workflow.md](workflow.md) | How the run works: start, the loop of every phase, the checks, the tools, the reports, the rules, the end | The run, at its start and after every summary |
| [phases/](phases) | One file for each phase: its tasks, checks and rounds | The run, one phase at a time |
| [tools/](tools) | Small scripts for the run's own database, tests and numbers. Tried on 2026-12-18 | The run |

## The phases

| Phase | What | Rounds, at least | Plan |
| --- | --- | --- | --- |
| [0](phases/00_setup.md) | Setup, and a record of today's numbers | 2 | |
| [1](phases/01_areas.md) | The area files of every state, the list of states that are on, and the data checks | 2 | Rollout phase 1 |
| [2](phases/02_pharmacy_list.md) | Which pharmacies are open, with name, address and kind | 3 | Rollout phase 2 |
| [3](phases/03_pharmacy_coordinates.md) | Where each pharmacy is, and the file in the repo | 3 | Rollout phase 2 |
| [4](phases/04_pharmacies_in_the_app.md) | The pharmacies in the app, New York on the new sources, the distance rules | 3 | Rollout phase 2 |
| [5](phases/05_candidate_sites.md) | The places that could host a clinic, for every state | 3 | Rollout phase 3 |
| [6](phases/06_backend.md) | Indexes, quick tests, and the cost of the whole country | 2 | Rollout phase 4 |
| [7](phases/07_pilot.md) | Pilot in Connecticut and West Virginia, in the run's own database | 2 | Rollout phase 5 |
| [8](phases/08_every_state.md) | Every state checked, and the results written down | 2 | Rollout phase 7, without turning them on |
| [9](phases/09_docs.md) | The docs | 2 | Rollout phase 8, the docs |
| [10](phases/10_finish.md) | The final check, the pull request and the end | 2 | |

That's 26 rounds at least. The goal allows 90 turns: each round is one turn, except those with long steps.

## What this build does

It builds the plan of [rollout.md](../rollout.md), phases 1 to 5, checks every state, and brings the docs up to date.
The data of every state is in the files and gets loaded, but only New York is on.

**Left to the owner:** loading the live database (rollout phase 6), turning other states on once the frontend can pick
a state, the refresh every three months, and Puerto Rico.

**Where it differs from the plan,** decided while this package was prepared:

| | Why |
| --- | --- |
| A file that's made from a download goes into `built_data/`, not `raw_data/` | The project's rules say that files in `raw_data/` stay exactly as downloaded |
| Puerto Rico's area file waits too | It comes with the rest of Puerto Rico ([decision 5](../README.md#decisions)) |
| Backend changes 7 and 8 wait: county names with their state, and the API's description | Only New York is on, so neither is needed yet. They come with the frontend that picks a state |
| The page "Data and limits" changes | It names New York's sources and numbers, and its test compares them with the README |
| The data files stay in what's deployed | Leaving them out changes what Vercel deploys, which is the owner's to decide. They fit: about 50 MB of the 500 allowed |
| Plans are timed in the run's own database, not on Vercel | The other states are on only there |
| OpenStreetMap's places come from Overpass alone, from its second server when the first fails, never from Geofabrik's extracts | Reading those extracts needs a package that isn't installed, and the run installs none. A state that fails on both servers goes without, and is named |

## What the goal text approves

Commits and pushes on the branch `worktree-usa-data`, one pull request into `master`, and downloading the data that
[sources.md](../sources.md) names, within the limits of the workflow. Everything else stays as the project's rules say: no
live database, no `.env`, no Vercel, Cloudflare or Atlas tools, no new packages.

## How long it takes

Most of a day, as a rough guess. The long steps measured while planning: looking up 57,000 addresses took 13 minutes,
reading the provider registry 2, and all API tests 6. OpenStreetMap's search allows one address a second, about 2,000
of them, and Overpass is slow and often busy.
