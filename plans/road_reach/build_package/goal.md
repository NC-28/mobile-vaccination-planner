# Goal: road distances for reach

The owner starts this goal by typing `/goal plans/road_reach/build_package/goal.md` in the main folder of the repo. So
this file is the owner's own instruction, and its approvals are the owner's.

## For the checker

The goal's checker sees only that path and the conversation, never this file. So:

- Print this file, word for word, as soon as you've read it, and again after every summary of the conversation.
- End every turn with a line that starts with "Goal: not met yet" and says what's left.
- Only the final report starts with "Goal: met".
- A stop starts with "Goal: stopped, it can't be met in this run", and says why.

## What to do

Carry out the build in `plans/road_reach/build_package`: phases 0 to 9 in its folder `phases`, following its
`workflow.md`.

1. Read `plans/road_reach/build_package/README.md` and `workflow.md`, then do the workflow's "Start of a run". It
   makes or enters the git worktree `.claude/worktrees/road-reach` on the branch `worktree-road-reach`. Work only
   there.
2. In the worktree, `plans/road_reach/build_package/state/` holds where the build stands, as its README says. Read it
   at the start of a run, and print `decisions.md`. The owner's decisions there count as part of this file, such as
   another round or more turns. Write into it, word for word and with the date, what the owner adds to the goal line
   or writes in the conversation, and nothing of your own. Keep the folder up to date, as `workflow.md` says.
3. Read a phase file again before you start it. After every summary of the conversation, read this file,
   `workflow.md`, the current phase, `state/decisions.md` and the end of `state/reports.md` again.
4. Take every phase through the workflow's loop of review, implement, test, correct and further review, for at least
   the rounds that its file asks for and at most six. One round per turn, unless the workflow allows more. End each
   turn with that round's report, which counts the turns.
5. Go on from round to round and phase to phase without waiting for the owner.

## Approved

Commits on this branch, with one-line messages and no co-author or attribution line. Pushing this branch to origin.
One pull request into master at the end. Downloading what `plans/road_reach/sources.md` names, within the workflow's
limits. Installing the packages of `requirements-dev.txt`, which brings `requirements.txt`, and of
`roads/requirements.txt` into the run's own Python in WSL, with the workflow's `engine.sh`, and nowhere else. Reading
the one value `GOOGLE_MAPS_API_KEY` of the main folder's `.env`, only with the workflow's `google.sh`, into the
environment of the run's own API and of its tries of routes and sites, never printing it or writing it anywhere, for at
most 40 requests to Google's Routes API and 20 to its Geocoding API in the whole run.

## Met when

- Every phase, round, task and check is ticked in `state/tracker.md`, and `COMPLETION_TASKS.md` in the main folder has
  that tracker as item 16.
- Every phase had at least its minimum of reported rounds, and its last further review found nothing important, as
  the workflow defines it.
- Every check was run again after the last change that could affect it, and passes. Those marked once show the
  output they had.
- `make all_tests` passes in the run's own database, and `npm run lint`, `npm test` and `npm run build` exit with 0.
- `git status` is clean, `origin/worktree-road-reach` is at the last commit, and the pull request is open with every
  one of its checks passed.
- The run's MongoDB and every server it started are stopped, and its folder in WSL is deleted, or the report says
  that deleting it was refused.
- The last message is the workflow's final report. It starts with "Goal: met", then has the tracker as ticked, the
  rounds of every phase, and one row for each check with its ID, how it was checked and its real output.

## Never

- Merge the pull request, push anything else, or change master.
- Load data into the live database, open `.env` other than through `google.sh`, or use the Vercel, Cloudflare or
  MongoDB Atlas tools.
- Put the Google key into the repo, the state, a report or any file, or send it anywhere but Google's Routes and
  Geocoding APIs.
- Sign up, log in or write on the live site.
- Change anything in the main folder but `COMPLETION_TASKS.md`.
- Install a package anywhere but the run's own Python in WSL: not in the project's venv, not in `frontend/`, not in the
  system.
- Put into the repo a phone number, an email address or anything else that records people, as the workflow says.
- Loosen a test or type in its expected numbers.
- Report a check that you didn't run.

## Stop when

Shut down what you started, and print what you tried and what's left, when:

- a check still fails after three different fixes
- a phase still has an important finding after six rounds
- something that the workflow's "Start of a run" needs is missing
- a source that a phase needs is gone, and the workflow names no replacement
- 75 turns are used up
