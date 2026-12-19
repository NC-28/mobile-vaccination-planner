# Phase 4: Pharmacies in the app

The loader reads the new pharmacy file, for the whole country, and New York switches to it. The distance rules
change, so that very wide counties work. And the docs and the page that describe the pharmacies change with them.

**Read first:** "The record" and "What changes for New York" in [pharmacies.md](../../pharmacies.md), and numbers 2,
4 and 5 of [backend_changes.md](../../backend_changes.md).

## Tasks

- **T4.1 The loader.** `vaccination_sites/load.py` reads `built_data/pharmacies.csv` and makes the records as they are
  today (pharmacies.md, "The record"). A row without coordinates is skipped and counted, as rows that can't be used are
  today. Loading changes only the sites without an owner, as now. The rule that keeps pharmacies of other states within
  10 km goes: every state's are loaded.
- **T4.2 The distance rule of vaccination sites.** In the loader and in `vaccination_sites/query.py`: a site has to be
  within 100 km of its county's center, or of any area of its county. The center stays in the rule, since the database
  only has the areas of the states that are on.
- **T4.3 The distance rule of mobile units.** In `mobile_units/query.py`: a unit's base has to be within 100 km of
  some county's center, or of any area. Find the nearest area with the index that the areas have on their location,
  not by measuring all of them.
- **T4.4 What describes the pharmacies.** Together, since the page's test compares them:
  - `vaccination_sites/README.md`: where the file comes from, both sources with their versions and dates, how it's
    built, and that it keeps only the rows and columns used, as decided.
  - In `README.md`, the line about vaccination sites under "What it covers", with New York's new number.
  - On the page "Data and limits", the row of vaccination sites in `frontend/src/pages/DataPage.jsx`: the sources, the
    date and the number, the same as the README. And the sentence about pharmacies under "What the numbers leave out".
  - `frontend/src/pages/DataPage.test.jsx` follows: its expected values keep coming from the docs.
  - `vaccination_sites/raw_data/medicaid_pharmacies.csv` goes: nothing reads it anymore.
- **T4.5 Tests.** The loader, read from the rows of a few states of the real file, as in T1.5. A pharmacy over 100 km from the center of Clark County,
  Nevada, but near one of its areas, is accepted by the API. One that's over 100 km from every area and from the center
  is refused. A mobile unit's base near Ridgecrest, in the east of Kern County, California, is accepted, and one at sea
  is refused. A person can still add a vaccination site in a county of a state that's off, near its center. Expected
  values come from the files, the database or constants.
- **T4.6 New York afterwards.** `load.sh`, then `county_numbers.py 36007`, and
  `county_numbers.py --state NY > tmp/after/ny_pharmacies.json`. Compare each county's "before" with
  `tmp/before/ny.json`. For every county that moved by more than 5 points, write into `tmp/after/ny_changes.md` which
  pharmacies make the difference, and why: one more, one less, or one in another place.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C4.1 | Loading | `load.sh`: as many vaccination sites as the file has rows with coordinates. A second `load.sh` writes nothing |
| C4.2 | Broome is the same | `county_numbers.py 36007`, the same as C0.6: 77.35, 93.67, 32,422 people, 6 sites |
| C4.3 | New York | In `tmp/after/ny_pharmacies.json`, at least 45 of 62 counties are within 1 point of before (46). Every one that moved by more than 5 points is explained in `ny_changes.md` |
| C4.4 | Very wide counties | Every row of the file with coordinates passes the new rule. The tests of T4.5 for Nevada pass |
| C4.5 | Mobile units | The tests of T4.5 for Ridgecrest and the sea pass |
| C4.6 | States that are off | The test of T4.5 for a site in such a state passes |
| C4.7 | The site | S2. The row of vaccination sites on the page has the README's number and the date of the README of `vaccination_sites` |
| C4.8 | Tests | S1 |
| C4.9 | Independent review (once) | S4 |
| C4.10 | The numbers (once) | S5: from the area files and the pharmacy file, the share of people within 5 km for 10 New York counties: the 5 that moved most, and 5 picked at random. They agree with `ny_pharmacies.json` within 0.1 points |

## Rounds

At least 3.

- **Round 1: It works.** T4.1 to T4.6. Checks C4.1 to C4.8.
- **Round 2: It holds (independent).** S4, and break it on purpose: a row with one coordinate, a county code that isn't
  in the Census, a site exactly 100 km away. Checks C4.1, C4.4 to C4.9.
- **Round 3: New York is right (independent).** S5, and read `ny_changes.md` against the file. Checks C4.2, C4.3 and
  C4.10.

## Commits

`Load the pharmacies of the whole country`, `Measure a site's distance from its county's areas too`,
`Describe the new pharmacy sources in the docs and on the data page`.
