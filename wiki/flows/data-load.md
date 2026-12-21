---
sources: makefile, common.mk, states/load.py, counties/load.py, areas/load.py, vaccination_sites/load.py, candidate_sites/load.py, candidate_sites/build.py, data/db_connect.py, data/checks.py, deployments/demo.py, data/bkup/demo.json, README.md, states/README.md, counties/README.md, areas/README.md, vaccination_sites/README.md, candidate_sites/README.md, frontend/src/pages/DataPage.jsx, frontend/src/pages/DataPage.test.jsx
checked: 377cb41
---

# From a downloaded file to MongoDB

This happens when someone runs `make load_data`, or `make load_demo` for the sample campaign. It ends with each collection the same as its files, people's own items untouched. Where each file came from is in each package's README and [Data](../../ARCHITECTURE.md#data). The rules for loading are in [Loading](../../docs/data/geospatial_design.md#loading).

## Steps: `make load_data`

1. The top `makefile` runs `python3 -m` with `states.load`, `counties.load`, `areas.load`, `vaccination_sites.load` and `candidate_sites.load`, in that order, each in its own process. Make stops at the first that fails, so the collections after it keep their old data.
2. Each module's `read_*()` reads its files and returns documents. It doesn't touch the database. `areas/load.py` reads the `census_tracts_<code>.txt` files of the states in `areas/states_on.txt`. `vaccination_sites/load.py` reads `BUILT_FILE`, `vaccination_sites/built_data/pharmacies.csv`, the pharmacies of every state, which the build step made from the web ([places](../packages/places.md)). The others open their files in raw_data/ and built_data/ by name.
3. The site loaders also read the Census files, not the collections. `candidate_sites/load.py` calls `read_counties()`, and `read_areas()` with the files of the states it's asked for, every state by default, to give each site its county, or the nearest area's of its own state. `vaccination_sites/load.py` takes the county from the file, and calls `read_counties()` and `read_areas()` with the files of the states that its file has, every state for `BUILT_FILE`, also those that are off, to check that a pharmacy is near its county's center or one of its areas. Given `codes`, as the tests do, both read only those states' rows and places. Both skip what they can't use, count it by reason, and print the counts.
4. Each `load_*()` calls `load_docs()` in `data/db_connect.py`. The two site loaders pass `owned_by(None)`, so only documents without an owner are compared and deleted, and, when they're asked for some states, `in_states()` of `states/load.py`, so only theirs. The loaders of areas and sites pass `index=COUNTY_FIPS`.
5. `load_docs()` refuses an empty list or a repeated `_id` before it changes anything. It makes the 2dsphere index, and the index it's given, writes what's new or changed, then deletes what's gone, and prints the counts. A document that didn't change keeps its `_id`.

## Steps: the sample campaign

1. `make save_demo OWNER=<username>` runs `deployments.demo` with `save`. `save()` writes that account's units, campaigns, results and scenarios to `data/bkup/demo.json`, without the owner. It refuses a plan that uses a site only that account can see.
2. `make load_demo OWNER=<username>` runs it with `load`. `load()` gives the saved items to that account with their saved ids, and adds only what's missing.

## Refreshing a source

1. Put the new file in the package's raw_data/, as downloaded, renamed after what it holds, and write the source and date in the package's README. Built files are the exception: `python -m candidate_sites.build --cache <folder>` writes the places' four, keeping only what the loader reads. The pharmacies are the other: `python -m vaccination_sites.build --cache <folder>` reads their sources and writes `BUILT_FILE` again, as [places](../packages/places.md) says.
2. Change the loader only if the file's format changed. Run the package's tests first: they load the raw files into the test database and compare the documents with the raw rows. Then `make check_data`, which checks every state's files, and `make load_data`.
3. Change what states the numbers: the counts in `README.md`, in `SOURCES` in `frontend/src/pages/DataPage.jsx` and in `ROWS` in `frontend/src/pages/DataPage.test.jsx`, and the dates in `frontend/src/pages/DataPage.jsx` and the package's README. The test finds the dates by the phrases around them, such as "networks as of" and "downloaded on", so keep those.
4. Sites that changed get new ids. Saved results keep each site's name, address and location, so they still show. `data/bkup/demo.json` and `frontend/src/example/` don't change by themselves: see [deployments](../packages/deployments.md).

## What can go wrong

| What | Where | What happens |
| --- | --- | --- |
| A file is missing | `open()` in `read_*()`, or `read_states_on()` for a state that's on | `FileNotFoundError`, or `ValueError` naming the state. Nothing changes |
| `areas/states_on.txt` is empty | `load_docs()` | `ValueError` (`NO_DOCS`), and nothing changes |
| A row of states, counties or areas can't be read | `read_*()` | `ValueError`, and nothing changes |
| A place's source names a county of another state | `read_candidates()` | refused, counted and listed |
| Two documents bring the same `_id` | `load_docs()` | `ValueError`, and nothing changes |
| A pharmacy row has no coordinates, or is bad or far from its county and its areas, or a building has no name | the site loaders | skipped and counted, without an error |
| A load stops halfway | `load_docs()` | the next load puts it right |
| `CLOUD_MONGO=1` is set in the shell, not on the make line | `common.mk` | make sets it to 0, so it loads the local database |

## What's saved, and what's worked out on each request

- Saved: the collections `states`, `counties`, `areas`, `vaccination_sites` and `candidate_sites`, each with a 2dsphere index on `location`, and the last three with an index on `county_fips`. The whole country loads from empty in about 19 seconds with 343 MB of memory, and again in about 16, writing nothing (phase 6 of the USA build, with a local database).
- Not saved: anything worked out from them, such as access, coverage or routes. The API works those out on each request.
- The coverage cache needs no clearing after a load, since its key holds the exact sites and areas.
