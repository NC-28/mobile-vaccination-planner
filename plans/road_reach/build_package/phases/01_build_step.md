# Phase 1: The engine and the build step

The engine's own Python, the region's roads, and `roads/build.py`, tried on one county.

**Read first:** [method.md](../../method.md), all of it, [sources.md](../../sources.md), and "A new package", "The
file" and "The build's cache" in [storage.md](../../storage.md). Then `vaccination_sites/build.py`, the other build
step, whose style and cache this one follows.

## Tasks

- **T1.1 The package.** `roads/` with the shape of the other place packages: `roads/requirements.txt` with
  `osrm-bindings==26.10.0` and `osmium==4.4.0`, `roads/makefile` from `common.mk`, `roads/README.md`, `roads/tests/`,
  and `roads` in `make all_tests`. Then `engine.sh`.
- **T1.2 The region's roads.** Download Geofabrik's Northeast with `get.sh`, as "Long steps" in the workflow says,
  until it says "done", with its `.md5` checked. The build step's first part keeps only the ways whose `highway` value
  has a speed in the profile's table (`speeds.highway` in `car.lua`), the ferries (`route=ferry`) and the turn
  restrictions (relations of `type=restriction`), with every node they use, and the nodes' tags, since gates and
  barriers are tags of nodes. It writes them into the cache once, and every later build reads them from there. With
  every kind of road, this took 451 s, 2.3 GB of memory and 536 MB on 2026-12-21.
- **T1.3 The profile.** The build step writes its profile into the cache, next to a copy of the engine's own `lib/`,
  from the engine's `car.lua`, with the three settings of [method.md](../../method.md#which-roads). It stops with the
  setting's name if one isn't there exactly once.
- **T1.4 The boxes.** A box is the one around some areas, made `MAX_ROAD_KM` wider on each side: in degrees of
  latitude, km divided by `KM_PER_DEGREE` of `access/coverage.py`, and of longitude, divided again by the cosine of
  the box's latitude farthest from the equator. A cut keeps every way with a node inside, in full, and the turn
  restrictions on them. The state's box is cut out of the region's roads once, and kept in the cache. Each county's
  box is cut out of the state's, and prepared with the engine: `extract` with the profile, then `partition` and
  `customize`, which is the engine's MLD. The build step runs each tool as `python -m osrm <tool>` with its own Python,
  `sys.executable`, and opens the engine with the algorithm `MLD`. The prepared files are deleted once the county is
  done. [method.md](../../method.md#one-county-at-a-time) has what this took.
- **T1.5 The road km.** The rules of "Asking the engine" in [method.md](../../method.md#asking-the-engine): the
  pharmacies of every state, read with `vaccination_sites/load.py`'s own function, the county's candidate sites with
  `candidate_sites/load.py`'s, and the areas with `areas/load.py`'s. Road km adds the two distances to the road that
  the engine's table gives, takes the straight line from `geo/distance.py` where that's more, and keeps nothing over
  `MAX_ROAD_KM`, nothing without a route, and no candidate site that isn't nearer than the area's pharmacy. Sites at
  one point make one row, since their road km is the same: New York has schools that share a point. For three
  areas of each county, picked at random with a fixed seed, it asks again with every pharmacy within `MAX_ROAD_KM` at
  once, and stops if the nearest differs: that's check R5. `MAX_ROAD_KM` is new in `access/validation.py`, as
  [backend_changes.md](../../backend_changes.md) says. Only `roads/build.py` imports the engine's packages, and only in
  the functions that use them, so the other packages and their tests never need them.
- **T1.6 The file, and going on.** The command is
  `python -m roads.build --cache <folder> --region <Geofabrik's file> <codes>`. A state's code builds every county of
  the state, then writes `roads/built_data/road_km_<code>.csv`, sorted as [storage.md](../../storage.md#the-file)
  says, and the lists of R6 to R9 into the cache. A county's code builds that county alone, into the cache. Each
  county's rows go into the cache once it's done, so a build that breaks off goes on with the next county. For each
  county it prints the areas, the rows, the seconds and how many of R5's areas agreed, and at the end the most memory
  that a step used. The cache doesn't know which code made it: after a change to `roads/build.py` that can change a
  row, delete the counties' rows in the cache before building again, and the region's roads or the state's box too if
  what they keep changed. Otherwise old rows would end up in the file.
- **T1.7 Tests.** With a stand-in for the engine, a function that answers tables from distances typed into the test:
  the example in method.md, kept and left out; the straight line as the least; the batches stop when the next
  straight line is longer; candidate sites of other counties are never asked; a site without a route isn't kept;
  every point within `MAX_ROAD_KM` of an area is inside its county's box, for points typed in around a county at 45
  degrees; the profile's three changes, and the stop when one is missing; the build step's list of `highway` values
  against the profile's speed table, read from `car.lua`'s text; the file's columns and order. And one test
  with the real engine: a small network written in the test as OpenStreetMap's XML, such as a grid of streets with a
  one-way street and a river with one bridge, where the expected road km is the length of the one possible way,
  worked out in the test from the network's own points. It's skipped where `osrm` can't be imported, so on GitHub,
  and runs with `road_py.sh -m pytest roads/tests`.
- **T1.8 One county.** `build.sh 36007` for Broome, with `run_in_background`, as "Long steps" in the workflow says: it
  makes the region's roads and New York's box first. Then read its rows. While planning, the same rules gave Broome
  75.76% of its people within 5 km by road, against 77.35% in a straight line.
- **T1.9 The wiki.** A page for `roads/`, `wiki/packages/roads.md`, in the shape of the other package pages, listed in
  `wiki/README.md`. `python wiki/check.py` fails as soon as `roads/makefile` is there and no page covers it. The page
  grows with each phase, as the workflow's rule for commits says.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C1.1 | The engine (once) | `road_py.sh -m osrm extract --version` prints `v26.10.0`. `py.sh -c "import osrm"` fails: the project's venv doesn't have it |
| C1.2 | The region's roads (once) | The `.md5` matches. The build step prints how many ways and restrictions it kept |
| C1.3 | The profile | The three settings are changed, each once. A profile with one of them missing stops the build with its name |
| C1.4 | Broome | Its build finishes, with its 3 areas of R5 the same. Each of its areas has at most one pharmacy row, every row is at least the straight line, and every candidate row is nearer than its area's pharmacy row. 75.76% of its people have a pharmacy row within 5 km, as while planning, or the report says why not. Its seconds and memory are in the report |
| C1.5 | Tests | S1, and `road_py.sh -m pytest roads/tests`, where the engine's test runs and passes |
| C1.6 | Independent review (once) | S4 |
| C1.7 | Clean | S6 |
| C1.8 | The wiki | `python wiki/check.py`, in PowerShell: no error, and no page behind |

## Rounds

At least 3.

- **Round 1: It works.** T1.1 to T1.9. Checks C1.1 to C1.5 and C1.8.
- **Round 2: It holds (independent).** S4, and break it on purpose, with the stand-in: a profile without one of the
  settings, two sites at one point, a pharmacy just across a state line that's nearer by road than any in the state,
  an area on an island without a ferry. Checks C1.3 to C1.8.
- **Round 3: Broome is right (independent).** S5: from Broome's rows, the tract file and the pharmacy file, every row
  at least the straight line, and the share of Broome's people whose pharmacy row is within 5 km. Checks C1.4 and
  C1.5.

## Commits

`Add the build step of the road distances`, `Test the build step with a stand-in and with the engine`.
