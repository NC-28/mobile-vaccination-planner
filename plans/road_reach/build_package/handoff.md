# Handoff

What the owner does before the run, while it works, and after it.

## Before the run

1. **Read the [decisions](../README.md#decisions), and change any you don't want.** The run follows them. A change is
   easiest before the run starts: in the plan's files, merged with this package.
2. **Merge the pull request that adds this package, then pull.** Run `git pull` in the main folder, or Sync in VS
   Code. The run reads goal.md there, and makes its worktree from `master`.
3. **Plug in the laptop and turn off sleep.** The run takes many hours, and the road build uses most of WSL's memory.
4. **Close what you don't need.** The build's biggest step needs about 3.6 GB of WSL's 7.7 GB. Your own MongoDB on
   port 27017 can stay on: the run starts its own, on 27138.
5. **Start a new session in VS Code, as always.** Opus 5.5, your usual effort, and the mode "auto". Type
   `/goal plans/road_reach/build_package/goal.md`. The session stays open.

Nothing else is needed. The run downloads the roads itself, about 1.8 GB, and keeps everything it makes in its own
folders: `.claude/worktrees/road-reach`, and `~/.cache/road-reach` in WSL, which it deletes at the end.

## While it works

It works only in `.claude/worktrees/road-reach`, and pushes its branch after every turn. Where it stands is in
`plans/road_reach/build_package/state/` there, or on GitHub on the branch `worktree-road-reach`: what's open and next,
the tracker, the history, every round's report, the lessons, and your decisions. If it stopped before its final
report, its last line says why:

| It says | What to do |
| --- | --- |
| "Goal paused", or it waits after a usage limit | Send "go on". This can also come after some rounds, without a fault |
| "Goal cleared after an unrecoverable error" | Fix what it names, such as a login or a full disk. Then type the same `/goal` line again |
| "Goal: stopped, it can't be met in this run", with what's left | Read what it tried. If you can fix the cause, type the same `/goal` line again. To allow more, such as another round, add it to that line once: the run writes it into `state/decisions.md`, and the plain line keeps it |
| It used up its 75 turns | Type `/goal plans/road_reach/build_package/goal.md, with 115 turns instead of 75`. The run writes it into `state/decisions.md` |

Typed again, it goes on with the first round that isn't ticked, so nothing is done twice. Leave the worktree as it
is: the run goes on with what's there, and its road km of the counties done so far stay.

## After the run

1. **Read its final report and the pull request.** The report has the link. The pull request says what's new, how
   it was checked, and what changes for New York.
2. **Look for campaigns with a radius over 25 km.** They can't be optimized after the merge until their radius is
   changed. Ask a session to look in the live database for you, which it may do only because you ask.
3. **Load the live database, before you merge.** The new collection `road_km` is only added, and today's live API
   doesn't read it, so nothing changes on the site yet. Merged first, the new API would find no road km, and every map
   and plan would fail until the load. Either ask a session to load it from the run's worktree, which it may do only
   because you ask, or run this yourself, in WSL, from the main folder:

   ```bash
   cd .claude/worktrees/road-reach
   source ~/.venvs/sesa/bin/activate
   export PYTHONPATH=$PWD
   set -a; source <(tr -d '\r' < ../../../.env); set +a
   make load_data CLOUD_MONGO=1
   ```

   It writes only what differs: the `road_km` records of New York's areas.
4. **Give the live API the Google key, before you merge.** In Vercel's project `vaccination-planner-api`, add
   `GOOGLE_MAPS_API_KEY` with the value from `.env`, for Production only, as sensitive, like the other secrets. Or ask
   a session to add it, which needs your OK to read it from `.env`. Today's API ignores it, and the merge's deploy
   picks it up. Without it, live routes stay straight lines, and sites you add are set on the map and measured in a
   straight line, and the pages say so.
5. **Merge the pull request, with a merge commit.** A squash would leave the wiki's `checked` commits off `master`, and
   its check would fail. `master`'s tests run, and Vercel puts it live a few minutes later, with the road km already
   there.
6. **Optimize your sample campaign again,** and its scenario of 500 doses. Its settings stay, but whom its sites reach
   is now by road. Sites of your own that you added before keep straight lines until you open each one and save it
   again, which measures it by road.
7. **Look at the live site.** The map of Broome says "by road", with the share that the run's report gives, about
   75.76% at 5 km. The details of an area give the road km. The sample's route gives road km and drive times, one
   request of the key's 100 a day for each of its units. A site that you add by its address says where Google found
   it, and reaches areas by road: one lookup, and about one request for its road km.
8. **What's left for later:**
   - The refresh of the road km with the pharmacies, every three months, as
     [storage.md](../storage.md#refreshes) describes.
   - Road km for each state that's turned on later.

There's nothing to clean up. The next session that you start after the merge deletes the worktree, its branch and its
temp files.
