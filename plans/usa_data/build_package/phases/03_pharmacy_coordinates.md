# Phase 3: Where each pharmacy is

The second half of the build step: coordinates and a county for every pharmacy, and the file that goes into the
repo. Nothing in the app changes yet.

**Read first:** [coordinates.md](../../coordinates.md), all of it, "Coordinates" in [sources.md](../../sources.md),
and "The pharmacy file" and "Corrections" in [storage.md](../../storage.md).

## Tasks

- **T3.1 The Census Geocoder.** Send the addresses in requests of 5,000, as sources.md describes, with the benchmark
  `Public_AR_Current` and the vintage `Census2020_Current`. Take an answer that says `Match`, exact or not. Refuse one
  in another state than the address. Keep the county code of each answer. Keep every answer in the cache.
- **T3.2 Medicare's supplier list.** Every row through its API, 1,000 at a time, with the standard `User-Agent` of
  Python's `urllib`. The pharmacies are the rows with "Pharmacy" in `specialitieslist`. An address is the same when
  the house number and the ZIP code are, and the first word of the street name after them too, in small letters.
- **T3.3 Mapped pharmacies.** Every `amenity=pharmacy` of OpenStreetMap, one state at a time, through Overpass, with the
  limits of the workflow: its main server, then its second one. Keep them in the cache. A state that fails on both has
  no mapped pharmacies, so its disagreements over 1 km stay unsure, and the report names it.
- **T3.4 When the two disagree.** The rule of coordinates.md: up to 1 km apart, the Census. Over 1 km, the one that has
  a mapped pharmacy within 200 m, if only one of them has. Otherwise the Census, marked unsure.
- **T3.5 OpenStreetMap's search.** For the ones still without coordinates, Nominatim, with the limits of the workflow.
  Take only an answer for a building, a house number or the street, in the same ZIP code or town.
- **T3.6 By hand.** Of the unsure ones and the ones still without coordinates, take the 30 that matter most: first the
  only pharmacy of a county, then those where the most people would gain or lose access. Look each one up on the web,
  such as the store's own page or a chain's store finder, and write what's found into `data/corrections.csv` with the
  address of the page in `why`. The rest stay as they are, and are listed in the report.
- **T3.7 The county.** From the Census answer. For the others, the county of the nearest area, from the area files of
  every state. The pharmacy has to be within 100 km of an area of that county. If it isn't, it's left out, by name.
- **T3.8 The file.** `vaccination_sites/built_data/pharmacies.csv`, with the columns of storage.md, sorted by ID,
  UTF-8 with Unix line ends. The corrections are applied last. A pharmacy without coordinates stays in the file with
  empty ones. `apart_km` is how far apart the Census and the supplier list put it, to 0.1 km, and empty unless both
  found it.
- **T3.9 The checks.** `data/state_checks.py` gets checks 2, 3, 5, 6 and 7 of [checks.md](../../checks.md), from the
  file. Check 6 passes when no pharmacy over 5 km apart is still unsure: a mapped pharmacy or a correction decided it.
  For check 11 it lists the counties without a pharmacy. The run compares them with the 185 of states.md, and names
  any new one in the report: the look by hand waits until its state is prepared.
- **T3.10 The official lists.** A script in `tmp/tools`, not in the repo, that downloads the lists of New York,
  Connecticut, Texas and Delaware as sources.md describes, compares them with the file, and keeps none of them.
- **T3.11 Tests.** The rule for disagreements, the choice of answers from OpenStreetMap's search, the corrections,
  and the county, each with a few typed-in rows. And a test that reads the real file: every row has the columns, an
  ID, and either both coordinates or none.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C3.1 | The Census found (once) | From the cache: at least 88% of the pharmacies of the 50 states and DC (90.1%) |
| C3.2 | With the supplier list (once) | From the cache: at least 95.5% (96.6%) |
| C3.3 | After OpenStreetMap's search | The rows of the file with coordinates: at least 98% (about 98.6%) |
| C3.4 | Disagreements | From `apart_km` in the file. Over 1 km apart: 4% to 7% of the ones with both (5.5%). Over 5 km: at most 1.5% (1.1%) |
| C3.5 | Every state | Check 3 for each state: at least 95% have coordinates. At most 3 states may be below, each named in the report with its reason. Alaska was the likeliest on 2026-12-17 |
| C3.6 | People near a pharmacy | People within 5 miles in a straight line, from the area files and this file: 89% to 94% (92.1%). Within 5 km: 84% to 89% (86.4%) |
| C3.7 | The official lists (once) | The script of T3.10. Kept: New York 96% or more by ID (96.7%), Texas's chain stores (`PHY TYPE` is `Community Multi`) 97% or more (97.8%), Connecticut 88% or more (89.0%). Delaware: 94% or more with the same ZIP code (96%). The other way: 95% or more of the Connecticut pharmacies kept are on its list (96.5%) |
| C3.8 | The right state and county | Every pharmacy is in the state of its address, and within 100 km of an area of its county |
| C3.9 | Corrections | Every row has a source in `why`, and its position is the one in the file |
| C3.10 | The file | Under 10 MB. Only the columns of storage.md. S6 |
| C3.11 | Care with the sources (once) | From the cache: at most 3,000 searches of OpenStreetMap, none closer than a second, and Overpass as the workflow says |
| C3.12 | Tests | S1 |
| C3.13 | Independent review (once) | S4 |
| C3.14 | The positions (once) | S5: 200 pharmacies picked at random. For each, how far its position is from the supplier list's and from the nearest mapped pharmacy. And the people within 5 miles, worked out again |

## Rounds

At least 3.

- **Round 1: It works.** T3.1 to T3.11. Checks C3.1 to C3.12. Its long steps take several turns, as the workflow
  allows.
- **Round 2: It holds (independent).** S4, and break it on purpose: an answer missing in the middle of a request, a
  supplier with the same house number on another street, a Census answer in the next state, a correction for an ID
  that isn't in the file. Checks C3.8 to C3.13.
- **Round 3: The positions are right (independent).** T3.6 if it isn't done, then S5. Checks C3.3 to C3.7 and C3.14.

## Commits

`Find where each pharmacy is`, `Keep corrections made by hand in one list`.
