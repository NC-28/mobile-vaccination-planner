# Phase 3: Loading

The collection `road_km`, its loader, and the rule that a state is on only with its road km. The app doesn't read the
collection yet: that's phase 4.

**Read first:** "The database" and "Loading" in [storage.md](../../storage.md), and `data/db_connect.py`'s
`load_docs()`.

## Tasks

- **T3.1 The queries.** `roads/query.py`: the collection's name, `ROAD_KM_COLLECTION`, the names of its fields, and a
  function that gives the records of a county's areas, by area.
- **T3.2 The loader.** `roads/load.py`: `read_road_km()` reads the files of the states that are on, as
  `areas/load.py`'s `read_states_on()` gives them, and makes one record for each area, as
  [storage.md](../../storage.md#the-database) says. A state that's on without its file raises `ValueError` with its
  code, before anything is written. `load_road_km()` writes them with `load_docs()`, with the index on `county_fips`.
- **T3.3 In `make load_data`.** `python3 -m roads.load`, first, so that a state that's on without its file stops the
  load before anything changes. It reads only files, so the order doesn't matter to the database.
- **T3.4 Tests.** The records against the file, read again in the test; an area without a pharmacy row; an area
  without any row; loading twice writes nothing; a state that's on without its file stops before anything changes,
  with a list of states of the test's own, as `areas/tests/test_load.py` turns states on. That state is one that gets
  no road file in this build, such as Nevada: Connecticut gets one in phase 7.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C3.1 | Loading | `load.sh`: `road_km` has one record for each of New York's 5,411 areas. A second `load.sh` writes nothing |
| C3.2 | The index | `explain()` of a lookup of Broome's records in `road_km` uses the index on `county_fips` (`IXSCAN`) |
| C3.3 | A state without its file (once) | With `NY` and `NV` in `areas/states_on.txt`, and no file for Nevada: `load.sh` stops, naming NV, and `county_numbers.py --counts` is the same as before. Then `git checkout areas/states_on.txt` |
| C3.4 | Size (once) | `collStats` of `road_km`: its size and its index's, in the report |
| C3.5 | Tests | S1 |
| C3.6 | Independent review (once) | S4 |
| C3.7 | Clean | S6 |

## Rounds

At least 2.

- **Round 1: It works.** T3.1 to T3.4. Checks C3.1 to C3.5.
- **Round 2: It holds (independent).** S4, and break it on purpose: a road file with an area that the tract file
  doesn't have, a row with a point that no site has, an empty file. Checks C3.1, C3.5 to C3.7.

## Commits

`Load the road distances of the states that are on`.
