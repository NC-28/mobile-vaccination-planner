# State of the build

Where the build of this package stands. The run keeps this folder up to date as it works, on its branch
`worktree-usa-data`, and commits and pushes it at the end of every turn. Follow it in
`.claude/worktrees/usa-data/plans/usa_data/build_package/state/`, or on GitHub on that branch. On `master` it holds
only this file until the build's pull request is merged.

| File | What's in it | When the run writes it |
| --- | --- | --- |
| `tracker.md` | Every phase, round, task and check, the turns used, and the commit the run started from | A round is ticked when its report is printed, a task or check when it's done and has passed |
| `reports.md` | The report of every round, word for word, oldest first | At the end of every turn |
| `open_items.md` | What's next, important findings still open, minor ones left open and why, checks that fail on purpose, and how much of each source's limit is used | At the end of every turn. It replaces what was there |
| `decisions.md` | What the owner decided while the build runs, in the owner's words, with the date | Only from the owner's own messages, never on the run's own |

## Going on in a new session

Type the same line as always: `/goal plans/usa_data/build_package/goal.md`. The run reads this folder in the
worktree, and goes on with the first round that isn't ticked, following `decisions.md`.

To allow more than the package does, such as another round or more turns, add it to that line once. The run writes it
into `decisions.md`, so the plain line keeps it from then on.
