---
sources: access/, geo/distance.py
checked: 1932349
---

# Access

`access/` finds the people with no vaccination site in range, and picks the sites for a campaign that would reach the most of them. It takes plain Python data, returns plain data, and never touches MongoDB, so it's tested alone. Reading the data is left to the place packages, saving results to `deployments/`. The data shapes are in [docs/access_contract.md](../../docs/access_contract.md), the method in [docs/access_algorithm.md](../../docs/access_algorithm.md) and [From access to a plan](../../ARCHITECTURE.md#from-access-to-a-plan), and its known limits in [Known limits](../../docs/access_algorithm.md#known-limits).

## Files

- `access/optimizer.py`: the entry points `optimize(campaign, areas, providers, candidates)` and `simulate(campaign, areas, providers, candidates, changes)`. The steps are `select_sites()` (greedy), `marginal_gain()`, `allocate_doses()` and `impact_metrics()`. It also holds `SIM_KEYS` and the field names other packages import (`SELECTED_SITES`, `SITE_ID`, `DOSES`, `CAMPAIGN_ID`, `METRICS`, `MAX_SITES`, `MOBILE_UNITS`, `UNAVAILABLE_SITE_IDS`, `DOSES_ALLOCATED`, `DOSES_UNUSED`).
- `access/baseline.py`: who has access today. `area_has_access()`, `underserved_areas()`, `baseline_coverage()`, `area_access()`, `nearest_provider()`, `providers_in_range()`.
- `access/coverage.py`: what a candidate site would reach. `within_radius()`, `reachable_areas()`, `coverage_matrix()`, `candidate_coverage()` and `cached_coverage_matrix()`.
- `access/cache.py`: coverage matrices in memory. `make_key()`, `get()`, `put()`, `clear()`, `size()`, `MAX_ENTRIES`.
- `access/validation.py`: `check_valid_campaign()`, `check_radius()`, `check_count()`, `is_whole()`, `is_number()`, `OptimizationError` and `DEFAULT_RADIUS_KM`.
- `access/geo.py`: only re-exports `geo/distance.py` and `geo/points.py`, so old imports keep working.
- `access/benchmark.py`: times the coverage code on made-up points. See Tests.

## How it connects

- `deployments/optimize.py` is the only caller of `simulate()`, and nothing outside the tests calls `optimize()` directly. `deployments/optimize.py` reads areas, vaccination sites (providers) and candidate sites with the `get_access_*()` functions of the place packages, and works out `max_sites`, `mobile_units` and the doses from the campaign's units and dates. See [deployments](deployments.md).
- `simulate()` copies the campaign and applies only the keys in `SIM_KEYS`, and drops any other without a word. `deployments/optimize.py` passes every setting that way, so a new input to the optimizer must be added to `SIM_KEYS`.
- `optimize()` copies the campaign's `id` into `campaign_id`, which `deployments/query.py` finds results by.
- `server/area_endpoints.py` calls `underserved_areas()`, `area_has_access()`, `area_access()`, `nearest_provider()` and `candidate_coverage()` for the access reports, and checks the radius in the URL against `MAX_DISTANCE_KM` from `geo/distance.py`.
- `campaigns/query.py` uses `check_radius()` and `check_count()`, `campaigns/form.py` uses `DEFAULT_RADIUS_KM`, and `mobile_units/query.py` uses `is_whole()`.
- `deployments/`, `routing/` and `server/deployment_endpoints.py` import the field names from `access/optimizer.py`.
- `vaccination_sites/query.py` and `candidate_sites/query.py` call `access.cache.clear()` after each add, update and delete. Apart from `put()` when the cache is full, nothing else in the app clears it.

## Rules it keeps

- A provider counts only if `active` is true, and one without `active` counts as active. A distance equal to the radius is in range.
- `optimize()` plans only for the underserved areas, and never counts an area twice: a pick's gain is the people in areas no earlier pick reached.
- Ties go to the smaller site id, since `select_sites()` takes the minimum of the negative gain and the id. The same input gives the same result.
- A site is left out before picking if its id is in `unavailable_site_ids` or its capacity is 0. A gain of 0 ends the picking. A pick that would get 0 doses is left out of the result.
- Bad numbers raise `OptimizationError`, a `ValueError`, so the API answers 400. A bool is not a number.
- The cache key is the exact ids and coordinates of the sites and areas, and the radius. The matrix covers only underserved areas, so the key changes whenever the providers change who is underserved. A hit hands back fresh copies, so a caller can change the result safely. The left-out sites are removed after the cache, so they never change a key.
- When the cache reaches `MAX_ENTRIES`, `put()` empties it all, then stores the new entry.
- `area_has_access()` stops at the first provider in range, and skips providers whose latitude alone is too far (`ROUNDING` covers float error at the edge). `within_radius()` skips the full distance in the same way.
- Distances come from `geo/distance.py`, whose `EARTH_RADIUS_KM` is MongoDB's, so a Python check and a database query agree on what's in range.

## Tests

- `access/tests/conftest.py` has seven small areas, three providers, four candidates and one campaign, on the equator, and empties the cache before each test. Expected numbers come from the worked example in `docs/access_algorithm.md` and from distances checked by hand.
- `access/tests/test_baseline.py` also checks the speed shortcuts against the plain distance on real places, read from the raw files by `areas/load.py` and `vaccination_sites/load.py`.
- `access/tests/test_benchmark.py` checks that the fast matrix equals `naive_matrix()` from `access/benchmark.py`. `access/tests/test_cache.py` covers hits, a new radius, the size limit, and that changing a result leaves the cache alone.
- The cache clearing on a site write is tested in `candidate_sites/tests/test_query.py` and `vaccination_sites/tests/test_query.py`.
- `deployments/tests/test_optimize.py` works out the picks, gains, doses and metrics again from MongoDB, so a change to picking or dose splitting must change it too.
- The benchmark, `python3 -m access.benchmark`, times four runs on 2,000 made-up areas and 100 made-up sites at 5 km: plain distance, the latitude skip, a first cached call and a second one. It prints times and checks nothing. See [Running the tests and the benchmark](../../docs/access_algorithm.md#running-the-tests-and-the-benchmark).

## Traps

- Out-of-state pharmacies are loaded only within `BORDER_KM` of an area (`vaccination_sites/load.py`), but the API takes a radius up to `MAX_DISTANCE_KM`. A campaign with a wider radius can miss pharmacies across the state line.
- A change to `radius_km` needs the providers read again for the new radius, as `deployments/optimize.py` does.
- `optimize()` reads `capacity` from every candidate. One without it raises `KeyError`.
- `doses_unused` from `optimize()` counts from the doses it was given. `deployments/optimize.py` sets it again from the doses in the settings.
- An add, update or delete through the API empties the cache. `make load_data` can't, but needs no restart, since the key holds the exact ids and coordinates. New code that writes sites should clear it in the same place the two site packages do.

## To change it

- How sites are picked or doses split: `access/optimizer.py`, its tests in `access/tests/`, `check()` in `deployments/tests/test_optimize.py`, and the worked example and limits in `docs/access_algorithm.md`.
- A new input or result field: `access/optimizer.py` (and `SIM_KEYS` for an input), `docs/access_contract.md`, `deployments/optimize.py`, and the models in `server/deployment_endpoints.py`.
- The default radius: `DEFAULT_RADIUS_KM` in `access/validation.py`, which the API and the form read. `README.md`, the Decisions of `ARCHITECTURE.md`, `docs/data/geospatial_design.md` and `vaccination_sites/tests/test_query.py` also state 5 km.
- The radius range or whole-number checks: `access/validation.py`. Other campaign limits are in `campaigns/query.py`.
- What counts as in range: `access/baseline.py` and `access/coverage.py` together, then the shortcut tests in `access/tests/test_baseline.py` and `access/tests/test_within_radius.py`.
- The cache's size or key: `access/cache.py`, `access/tests/test_cache.py` and [Caching](../../ARCHITECTURE.md#caching).
