# Phase 4: Access by road

The API reads road km: who has access, whom a candidate site reaches, the optimizer, the scenarios, and the reports
of an area. Own sites stay straight lines until phase 6.

**Read first:** [backend_changes.md](../../backend_changes.md), all of it, and "What's kept, and why that's enough" in
[method.md](../../method.md). Then the wiki's pages of [access](../../../../wiki/packages/access.md),
[places](../../../../wiki/packages/places.md) and [a plan](../../../../wiki/flows/plan.md).

## Tasks

- **T4.1 The areas.** `get_access_areas()` and `get_access_area()` give each area its `pharmacy_km` and
  `candidate_km`, from `road_km`. `docs/access_contract.md` says what they are.
- **T4.2 Providers and candidates.** `get_access_providers()` gives only the account's own sites. A candidate site
  carries `owner` when it has one.
- **T4.3 The access code.** Numbers 4 and 5 of backend_changes.md, in `access/baseline.py` and `access/coverage.py`.
  `within_radius()` and the latitude shortcut stay for own sites.
- **T4.4 The cache key.** Number 6.
- **T4.5 The largest radius.** `MAX_ROAD_KM` in `check_radius()`, `radius_arg()` and the campaign form: numbers 7 and
  8, with the reason in the message.
- **T4.6 The reports of an area.** Numbers 9, 10 and 14: the access report, the nearest site, and the descriptions in
  `server/area_endpoints.py`.
- **T4.7 Tests.** As "Tests" in backend_changes.md says. The worked example in `docs/access_algorithm.md` gets the
  road km that `access/tests/conftest.py` types in, and its expected numbers follow from them, worked out in the doc
  step by step.
- **T4.8 New York afterwards.** `load.sh`, then `county_numbers.py 36007`, and
  `county_numbers.py --state NY > tmp/after/ny_road.json`. Compare each county's "before" with `tmp/before/ny.json`.
  Into `tmp/after/ny_changes.md`: the five counties whose share drops most, which areas make the difference, and why
  their roads are longer, from the road file and the lists of phase 2.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C4.1 | Tests | S1 |
| C4.2 | No county gains | In `tmp/after/ny_road.json`, every county's "before" is at most its "before" in `tmp/before/ny.json` |
| C4.3 | Broome | `county_numbers.py 36007`: "before" is the share that phase 2's S5 found for Broome, and the plan picks sites if anyone lacks access |
| C4.4 | The biggest drops (once) | The five counties have their reasons in `tmp/after/ny_changes.md` |
| C4.5 | The largest radius | A campaign saved with a radius of 26 km answers 400 with the reason. The form's radius has 25 as its highest value. A radius of 25 works |
| C4.6 | Own sites | Tests: an own vaccination site gives access in a straight line, an own candidate site reaches areas in a straight line, and both only for their owner. From phase 6 on, these are own sites without road km |
| C4.7 | The cache | A test: the same sites and areas with other road km give another matrix |
| C4.8 | The reports | Tests: the access report lists the nearest pharmacy by road when it's in range, and the nearest site answers `null` for an area with nothing within 25 km |
| C4.9 | Independent review (once) | S4 |
| C4.10 | The numbers (once) | S5: from the road file and the tract file, the share of people with access by road at 5 km for 10 New York counties: the 5 that dropped most, and 5 picked at random. They agree with `ny_road.json` within 0.01 points |
| C4.11 | Clean | S6 |

## Rounds

At least 3.

- **Round 1: It works.** T4.1 to T4.8. Checks C4.1 to C4.8.
- **Round 2: It holds (independent).** S4, and break it on purpose: an area without its `road_km` record, which has to
  fail with an error naming the area, a candidate site at a point that's in no area's `candidate_km`, an own site at
  the point of a loaded one, a radius of exactly 25. Checks C4.1, C4.5 to C4.9, C4.11.
- **Round 3: New York is right (independent).** S5, and read `ny_changes.md` against the file. Checks C4.2 to C4.4
  and C4.10.

## Commits

`Measure access and reach by road`, `Allow a radius of at most 25 km`, `Answer an area's reports by road`.
