# Phase 5: Candidate sites

The five kinds of places that could host a clinic, from national sources, for every state. New York's own files go.
The docs and the page that describe these places change with them.

**Read first:** [candidate_sites.md](../../candidate_sites.md), all of it, "Candidate sites" in
[sources.md](../../sources.md), and "Files in the repo" in [storage.md](../../storage.md).

## Tasks

- **T5.1 The downloads.** Into `candidate_sites/raw_data/`, exactly as downloaded:
  - `nces_public_schools.txt`: the `.TXT` from the schools' zip of 2025-26, as it is in the zip
  - `nces_colleges.txt`: the `.TXT` from the colleges' zip of 2025-26
  - `usgs_townhalls_1.geojson` and on: the answers of the USGS service, 2,000 places each, with the same `outFields`,
    `outSR`, order and `f=geojson` as New York's file today, and `where=1=1`
- **T5.2 The built files.** Into `candidate_sites/built_data/`, made by a new module `candidate_sites/build.py`, run as
  `python -m candidate_sites.build --cache tmp/cache`, which can stop and go on like the pharmacies' build step:
  - `nces_online_schools.csv`: the `NCESSCH` of every school whose `VIRTUAL` is `Full Virtual` in the school
    characteristics of 2024-25
  - `nces_college_types.csv`: `UNITID`, `DEGGRANT`, `SECTOR` and `CYACTIVE` from NCES's directory `HD2024`. The
    directory also has names and phone numbers of people, which stay out
  - `imls_libraries.csv`: the 12 columns of the library survey's outlet file that sources.md names. The phone numbers
    stay out
  - `osm_community_centres.geojson`: every `amenity=community_centre` of every state, through Overpass, with the
    limits of the workflow. A state that fails on both servers goes without, and the report names it. Only the 6 tags
    that the loader reads
- **T5.3 The loader.** `candidate_sites/load.py` with the rules of candidate_sites.md, for each kind: what's left out,
  the fields, the county (the source's, if the 2020 Census has it, else the nearest area's, and always the nearest
  area's in Connecticut), the state check, and the capacity of 250. Only the 50 states and DC.
- **T5.4 What goes.** The files from New York's Education Department, New York's own files of town halls and community
  centers, and their parts of the README. Also `raw_data/extract_community_centres.py`: Overpass replaces it. A script
  that makes a built file is in the package, never in `raw_data/`.
- **T5.5 What describes the places.** Together, since the page's test compares them:
  - `candidate_sites/README.md`: each file's source, version and date, and for a built file how it's made. Keep
    its link to FEMA, and the capacity of 250 in `DEFAULT_CAPACITY`: a frontend test reads both
  - in `README.md`, the line "Where a clinic could go", with New York's new numbers
  - on the page "Data and limits", the rows of these places in `DataPage.jsx`: the sources, dates and numbers, as the
    README has them. One row for each source
  - `DataPage.test.jsx` follows, with its expected values still from the docs
- **T5.6 The checks.** `data/state_checks.py` gets checks 9 and 10 of [checks.md](../../checks.md), and prints each
  state's count of each kind for check 8. The run compares those with [states.md](../../states.md) in C5.2: the
  command reads files of the repo, never the plan.
- **T5.7 Tests.** Each rule with a few typed-in rows: an online school, a school in a detention center, a college
  without degrees, the branch of a college that gives them, a prison program, a bookmobile, a closed library, a
  community center without a name. The county in Connecticut. The loader, read from the real files of a few states,
  as in T1.5.
- **T5.8 New York afterwards.** `load.sh`, then `county_numbers.py 36007`.

## Checks

The numbers of 2026-12-17 are in brackets. For the 50 states and DC.

| ID | What | How, and when it passes |
| --- | --- | --- |
| C5.1 | How many of each | Schools 96,200 to 102,200 (99,207). Colleges 4,010 to 4,440 (4,225). Libraries 16,200 to 17,200 (16,701). Town halls 19,830 to 21,060 (20,448). Community centers with a name 12,200 to 15,000 (about 13,600) |
| C5.2 | What's left out, and each state | What's left out is within 10% of the numbers in candidate_sites.md, which include Puerto Rico. Each state's count of each kind is within 5% of states.md (check 8), or the report says why |
| C5.3 | Counties without any site | Only Loving (TX), Kalawao (HI) and Buffalo (SD), counting schools, colleges, libraries and town halls |
| C5.4 | Where they are | Every site is within 100 km of an area of its county. Every site in Connecticut has a 2020 county, `09001` to `09015` |
| C5.5 | Broome | `county_numbers.py 36007`: after 93.67 (93.67 with the new places, on 2026-12-17) |
| C5.6 | Nothing personal | The community centers have only the 6 tags. The library file has no phone numbers, the college file no names. S6 |
| C5.7 | The site | S2 |
| C5.8 | Tests | S1 |
| C5.9 | Independent review (once) | S4 |
| C5.10 | The numbers (once) | S5: from the files in `raw_data/` and `built_data/`, its own count by kind and state, against the loader's and states.md's |

## Rounds

At least 3.

- **Round 1: It works.** T5.1 to T5.8. Checks C5.1 to C5.8. Overpass for 51 states takes several turns, as
  the workflow allows.
- **Round 2: It holds (independent).** S4, and break it on purpose: a school with its county code missing, a college
  branch whose main college isn't in the directory, a library in Connecticut, a town hall without a name. Checks C5.3,
  C5.4, C5.6 to C5.9.
- **Round 3: The numbers are right (independent).** S5. Checks C5.1, C5.2, C5.5 and C5.10.

## Commits

`Add the national lists of schools, colleges, libraries and town halls`, `Add the community centers of every state`,
`Load the candidate sites of the whole country`, `Describe the new sources of places in the docs and on the data page`.
