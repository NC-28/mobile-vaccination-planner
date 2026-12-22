# Road distances for reach: build package

Everything that a `/goal` run needs to build the [road plan](../README.md) without the owner. One run carries it out in
a worktree of its own, on the branch `worktree-road-reach`, and ends with a pull request. The owner loads the live
database from that worktree, and then merges it.

**Status:** prepared on 2026-12-21. Not started yet. Once it runs, where it stands is in [state/](state/README.md), on
the branch `worktree-road-reach`.

## How to use it

1. Merge the pull request that adds this folder, then run `git pull` in the main folder. The run reads goal.md there,
   and makes its worktree from `master`.
2. Read [handoff.md](handoff.md), "Before the run".
3. In a new session, in the main folder, type `/goal plans/road_reach/build_package/goal.md`.

## How a goal works

- `/goal` sets a condition, and the session keeps working until a separate checker finds it met. The checker looks
  after every turn. It sees only the condition and the conversation: it can't read files or run commands.
- Here the condition is the path of [goal.md](goal.md). The run reads the file, and prints it after reading it and
  after every summary of the conversation, so the checker sees what it asks. Every turn ends with "Goal: not met yet"
  and what's left. The final report starts with "Goal: met", and a stop with "Goal: stopped".
- The same way built the whole country's data, from the package in `plans/usa_data/build_package`, in 57 turns.
- Typed again, the same line goes on where the run stopped: the run starts with the first round that isn't ticked,
  and follows the owner's decisions in [state/](state/README.md). Something added to the line once, such as another
  round, is written there, so the plain line keeps it.
- goal.md approves commits and pushes on the run's branch, one pull request, the downloads that
  [sources.md](../sources.md) names, the engine's own Python in WSL, and a few requests to Google's Routes and
  Geocoding APIs with the key in `.env`. It doesn't approve loading the live database or changing Vercel: those are for
  the owner, after the run ([handoff.md](handoff.md)).

## What's in it

| File | What's in it | Who reads it |
| --- | --- | --- |
| [goal.md](goal.md) | The goal: what to do, what's approved, when it's met, what never happens, and when to stop | The owner starts it, the run follows it |
| [handoff.md](handoff.md) | What the owner does before, during and after the run | The owner |
| [workflow.md](workflow.md) | How the run works: start, the loop of every phase, the checks, the tools, the long steps, the reports, the rules, the end | The run, at its start and after every summary |
| [phases/](phases) | One file for each phase: its tasks, checks and rounds | The run, one phase at a time |
| [tools/](tools) | Small scripts for the run's own database, its engine, the tests and the numbers. Tried on 2026-12-21 | The run |
| [state/](state/README.md) | Where the build stands and how it got there. The run keeps it on its branch | The owner, to follow the build. The run, at its start |

## The phases

| Phase | What | Rounds, at least | Rollout |
| --- | --- | --- | --- |
| [0](phases/00_setup.md) | Setup, and a record of today's numbers | 2 | |
| [1](phases/01_build_step.md) | The engine and the build step, tried on one county | 3 | Phase 1 |
| [2](phases/02_new_york.md) | New York's road km, all 62 counties, and their checks in `data/state_checks.py` | 2 | Phase 2 |
| [3](phases/03_loading.md) | The collection, loading, and a state on only with its road km | 2 | Phase 3 |
| [4](phases/04_access.md) | Access by road in the API | 3 | Phase 4 |
| [5](phases/05_pages.md) | What people see, the saved answers, the sample and the example | 3 | Phase 5 |
| [6](phases/06_google.md) | Routes by road, and sites that people add by their address and by road, with Google, and straight lines and the map when it can't answer | 3 | Phase 6 |
| [7](phases/07_pilot.md) | Pilot in Connecticut | 2 | Phase 7 |
| [8](phases/08_docs.md) | The docs and the wiki | 2 | Phase 8 |
| [9](phases/09_finish.md) | The final check, the pull request and the end | 2 | |

That's 24 rounds at least. The goal allows 75 turns: each round is one turn, except those with long steps.

## What this build does

Phases 1 to 8 of [rollout.md](../rollout.md): New York's road km, built, loaded and used by the app, the pages, routes
by road from Google's Routes API, sites that people add found by their address and measured by road with Google, and
Connecticut as the pilot, built and checked but off.

**Left to the owner:** phase 9 of the rollout, after the run: campaigns with a radius over 25 km, loading the live
database from the run's worktree, the Google key in Vercel, then the merge, the sample campaign optimized again, and a
look at the live site. Then the refresh with the pharmacies, and other states when they're turned on.

**Where it differs from the plan,** decided while this package was prepared:

| | Why |
| --- | --- |
| The engine's own Python lives in the run's folder in WSL, and gets the project's packages for tests too, from `requirements-dev.txt` | The build step reads the repo's files with the loaders' own functions, which need them, and its tests with the real engine need pytest. The project's own venv stays as it is |
| The build step runs in the background, and the turn waits for it | Cutting a box and preparing it can't stop in the middle, and New York takes about two hours, while a command may take 10 minutes at most. Each finished county is kept, so a build that breaks off goes on where it was |
| R5 is checked during the build, for three areas of each county | Checking 200 areas afterwards would prepare most counties' boxes a second time |
| The engine prepares each box with `partition` and `customize`, not `contract` | Brooklyn's box took 13 seconds instead of 224, with the same road km |

## What goal.md approves

Commits and pushes on the branch `worktree-road-reach`, one pull request into `master`, the downloads that
[sources.md](../sources.md) names, and installing the packages of `requirements-dev.txt` and `roads/requirements.txt`
into the run's own Python in WSL, with `tools/engine.sh`. And reading the one value `GOOGLE_MAPS_API_KEY` of the main
folder's `.env`, with `tools/google.sh`, for at most 40 requests to Google's Routes API and 20 to its Geocoding API in
the whole run. Everything else stays as the project's rules say: no live database, nothing else of `.env`, no Vercel,
Cloudflare or Atlas tools, and no package in the project's own venv or in `frontend/`.

## How long it takes

Most of a day, as a rough guess. The long steps measured while planning: downloading the Northeast took 13 minutes,
keeping its roads 8, cutting out New York's box 6, and one county 1.5 to 3.7 minutes, so New York's 62 counties about
two hours. All API tests take about 5 minutes.
