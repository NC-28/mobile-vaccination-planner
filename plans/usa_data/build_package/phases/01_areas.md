# Phase 1: Areas for every state

The area files of every state and DC, a list of the states that are on, and the command for the data checks.
Afterwards the app works exactly as before: only New York is on.

**Read first:** [areas.md](../../areas.md), "Areas, counties and states" in [sources.md](../../sources.md), and the
summary in [states.md](../../states.md).

## Tasks

- **T1.1 The files.** For the 49 other states and DC, 50 files, download `CenPop2020_Mean_TR<state FIPS>.txt` into
  `areas/raw_data/census_tracts_<code>.txt`, with the code in small letters, like New York's `census_tracts_ny.txt`.
  Keep every byte as it came, and note each file's SHA-256 in `tmp/cache/areas.sha256`. Not Puerto Rico's: it comes
  later.
- **T1.2 Which states are on.** `areas/states_on.txt`, with one state code on each line, and only `NY` in it. The
  areas loader loads the areas of these states only, and refuses a code without a file, by name. Other packages need
  the areas of every state: they get them from a function or constant of `areas/load.py`, so that nothing reads the
  folder in a second way.
- **T1.3 The README.** `areas/README.md` names the files once, by their pattern: the address, the date of download,
  how many there are, and that they're kept as downloaded. And it says what `states_on.txt` does.
- **T1.4 The data checks.** A new module `data/state_checks.py`, run as
  `python -m data.state_checks [state codes]` and as `make check_data`. Without codes, it checks all 51. For each state
  it prints one row with every check and whether it passed, and it exits with 1 if one failed. In this phase it has
  check 1 of [checks.md](../../checks.md): the people in each county's areas add up to the county's population in
  `counties/raw_data/census_counties.txt`. Later phases add their checks. It reads files only, no database.
- **T1.5 Tests.** The loader loads only the states that are on. A state that's off adds nothing, and turning it off
  again deletes its areas. Reading a state gives the rows of its file. A code without a file is refused. The check
  finds a county that doesn't add up, on a copy changed on purpose. Expected values come from the files. Tests read
  the files of a few states, never all 51: New York, Connecticut, Nevada, Maryland and DC. Every state is checked by
  `make check_data`, at each refresh.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C1.1 | The files (once) | 51 files `census_tracts_*.txt`. Each of the 50 new ones has the SHA-256 noted at download, and a second download of three of them, picked at random, is the same |
| C1.2 | Check 1 for all states | S3 without codes: check 1 passes for all 51. 84,414 areas and 331,449,281 people in all |
| C1.3 | Only New York is loaded | `load.sh`, then `county_numbers.py --counts`: 5,411 areas |
| C1.4 | Turning states on and off | `NY`, `CT` and `WV` in `states_on.txt`, then `load.sh`: 6,840 areas. Back to only `NY`, then `load.sh`: 5,411. Then `git diff areas/states_on.txt` shows nothing |
| C1.5 | Broome is the same | `county_numbers.py 36007`, the same as C0.6 |
| C1.6 | Tests | S1 |
| C1.7 | Independent review (once) | S4 |
| C1.8 | Clean | S6 |

## Rounds

At least 2.

- **Round 1: It works.** T1.1 to T1.5. Checks C1.1 to C1.6 and C1.8. Further review: against this file, line by
  line. Did anything else change?
- **Round 2: It holds (independent).** Break it on purpose, in a copy, and see the tests catch it: a file missing, an
  empty `states_on.txt`, a code without a file, a county with one person less. Checks C1.4 to C1.8.

## Commits

`Add the Census area files of every state`, `Load only the areas of the states that are on`,
`Check that every county's areas add up`.
