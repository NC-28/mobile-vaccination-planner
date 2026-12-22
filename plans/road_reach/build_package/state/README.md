# State of the build

Where the build of this package stands, and how it got there. The run keeps this folder up to date as it works, on
its branch `worktree-road-reach`, and commits and pushes it at the end of every turn. Follow it in
`.claude/worktrees/road-reach/plans/road_reach/build_package/state/`, or on GitHub on that branch. On `master` it holds
only this file until the build's pull request is merged.

| File | What's in it | When the run writes it |
| --- | --- | --- |
| `open_items.md` | Its first line: the status, with the date, turn and commit. Then the next step and what it needs, important findings still open, what waits for a later phase, minor findings left open and why, checks that fail on purpose, and how much of each source's limit is used | At the end of every turn. It replaces what was there |
| `tracker.md` | Every phase, round, task and check, the turns used, and the commit the run started from | A round is ticked when its report is written, a task or check when it's done and has passed. Boxes are only ticked or added, and a phase's box gets its start commit: none is reworded or taken out |
| `history.md` | How the build went: one row for each round, with its turns, date, result and last commit | A row when a round's report is written. Rows are never changed |
| `reports.md` | The report of every round, word for word, oldest first | At the end of every turn |
| `lessons.md` | The traps of this computer, its tools and its sources, each with what to do instead | When a new trap costs a try, or a line is no longer true |
| `decisions.md` | What the owner decided while the build runs, numbered and dated, in the owner's words | Only from the owner's own messages, never on the run's own. A decision that's changed stays, struck through, with the new one below |

**Rules.** Each fact stands in one file, and the others point to it. Where a file here and the code disagree, the code
wins, and the file is corrected. What goes in here follows the repo's rules: no phone number, no email address, and no
path outside the worktree.

## Going on in a new session

Type the same line as always: `/goal plans/road_reach/build_package/goal.md`. The run enters the worktree and reads,
in this order:

1. `open_items.md`: the status and the next step.
2. `lessons.md`.
3. `decisions.md`, which it prints.
4. `git log --oneline -5`. The newest commit starts with "Record": the state's own, made after the last report.
   Anything above it wasn't made by the run, so it reads that change before going on.
5. The tracker and the last report in `reports.md`.

Then it checks that the tests still pass, as "Start of a run" in the workflow says, and goes on with the first round
that isn't ticked.

To allow more than the package does, such as another round or more turns, add it to that line once. The run writes it
into `decisions.md`, so the plain line keeps it from then on.
