# The whole USA: build package

Everything that a `/goal` run needs to build the [data plan](../README.md) without the owner. One run carries it out
in a worktree of its own, on the branch `worktree-usa-data`, and ends with a pull request. The owner merges it, and
then loads the live database.

**Status:** prepared on 2026-12-18, and being built since. Where it stands: [state/](state/README.md), on the branch
`worktree-usa-data`.

## How to use it

1. Merge the pull request that adds this folder, then run `git pull` in the main folder. The run reads goal.md
   there, and makes its worktree from `master`.
2. Read [handoff.md](handoff.md), "Before the run".
3. In a new session, in the main folder, type `/goal plans/usa_data/build_package/goal.md`.

## How a goal works

- `/goal` sets a condition, and the session keeps working until a separate checker finds it met. The checker looks
  after every turn. It sees only the condition and the conversation: it can't read files or run commands.
- Here the condition is the path of [goal.md](goal.md). The run reads the file, and prints it after reading it and
  after every summary of the conversation, so the checker sees what it asks. Every turn ends with "Goal: not met yet"
  and what's left. The final report starts with "Goal: met", and a stop with "Goal: stopped".
- Tried on 2026-12-18 with a small goal file of two turns, started the same way: the run read the file, the checker
  kept it going after the first turn, named what was missing, and ended it after the second.
- Typed again, the same line goes on where the run stopped: the run starts with the first round that isn't ticked,
  and follows the owner's decisions in [state/](state/README.md). Something added to the line once, such as another
  round, is written there, so the plain line keeps it.
- goal.md approves commits and pushes on the run's branch, one pull request, and the downloads of the data plan. It
  doesn't approve loading the live database: that's for the owner, after the merge ([handoff.md](handoff.md)).

## What's in it

| File | What's in it | Who reads it |
| --- | --- | --- |
| [goal.md](goal.md) | The goal: what to do, what's approved, when it's met, what never happens, and when to stop | The owner starts it, the run follows it |
| [handoff.md](handoff.md) | What the owner does before, during and after the run | The owner |
| [workflow.md](workflow.md) | How the run works: start, the loop of every phase, the checks, the tools, the reports, the rules, the end | The run, at its start and after every summary |
| [phases/](phases) | One file for each phase: its tasks, checks and rounds | The run, one phase at a time |
| [tools/](tools) | Small scripts for the run's own database, tests and numbers. Tried on 2026-12-18 | The run |
| [state/](state/README.md) | Where the build stands and how it got there: what's open and next, the tracker, the history, every round's report, the lessons, and the owner's decisions. The run keeps it on its branch | The owner, to follow the build. The run, at its start |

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

## What goal.md approves

Commits and pushes on the branch `worktree-usa-data`, one pull request into `master`, and downloading the data that
[sources.md](../sources.md) names, within the limits of the workflow. Everything else stays as the project's rules say: no
live database, no `.env`, no Vercel, Cloudflare or Atlas tools, no new packages.

## How long it takes

Most of a day, as a rough guess. The long steps measured while planning: looking up 57,000 addresses took 13 minutes,
reading the provider registry 2, and all API tests 6. OpenStreetMap's search allows one address a second, about 2,000
of them, and Overpass is slow and often busy.
