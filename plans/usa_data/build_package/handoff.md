# Handoff

What the owner does before the run, while it works, and after it.

## Before the run

1. **Merge the pull request that adds this package.** The run makes its worktree from `master`.
2. **Plug in the laptop and turn off sleep.** The run takes many hours.
3. **Start a new session in VS Code, as always.** Opus 5.5, your usual effort, and the mode "auto". Open
   [goal.md](goal.md), copy all of it, and paste it: the whole file is the goal, and it starts with `/goal`. The
   session stays open.

Nothing else is needed. The run starts its own MongoDB on port 27128 and leaves yours on 27017 alone, so other
sessions can go on working meanwhile, also with tests.

## While it works

It works only in `.claude/worktrees/usa-data`, and pushes its branch after every phase. Look in now and then. If it
stopped before its final report, its last line says why:

| It says | What to do |
| --- | --- |
| "Goal paused", or it waits after a usage limit | Send "go on". This can also come after some rounds, without a fault |
| "Goal cleared after an unrecoverable error" | Fix what it names, such as a login or a full disk. Then paste goal.md again |
| It stopped by itself and printed what's left | Read what it tried. If you can fix the cause, paste goal.md again |
| It used up its 90 turns | Paste goal.md again, with the 90 at its end changed to a higher number |

Pasted again, it goes on with the first round that isn't ticked, so nothing is done twice. Leave the worktree as it
is: the run goes on with what's there.

## After the run

1. **Read its final report and the pull request.** The report has the link. The pull request says what's new, how
   it was checked, and what changes for New York.
2. **Merge the pull request.** `master`'s tests run, and Vercel puts it live a few minutes later. The page "Data and
   limits" then names the new sources, but the live database still has the old data.
3. **Load the live database, right after.** That's the one step the build leaves to you, since it changes what
   everyone sees. Either ask a session to load the data into the live database, which it may do only because you ask,
   or run this in WSL yourself:

   ```bash
   cd /mnt/c/Users/nihaa/Documents/NYU/CS-UY4513/mobile-vaccination-planner
   git pull
   source ~/.venvs/sesa/bin/activate
   set -a; source <(tr -d '\r' < .env); set +a
   make load_data CLOUD_MONGO=1
   ```

   It writes only what differs, and keeps the sites that people added. It sends about 80 MB, and the free plan has
   512 MB.
4. **Look at the live site.** The page "Data and limits" has the new numbers. The map of Broome says 77.35%. Your
   sample campaign needs to be optimized once more, since the loaded sites have new IDs.
5. **What's left for later:**
   - Turning other states on: a frontend that can pick a state, and backend changes 7 and 8 of
     [backend_changes.md](../backend_changes.md). [states.md](../states.md) says which states are ready.
   - The refresh of the pharmacies every three months, in January, April, July and October, as
     [storage.md](../storage.md#refreshes) describes.
   - Puerto Rico.

There's nothing to clean up. The next session that you start after the merge deletes the worktree, its branch and its
temp files.
