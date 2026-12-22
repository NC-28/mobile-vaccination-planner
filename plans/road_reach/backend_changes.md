# What changes in the backend

Today every distance in `access/` is a straight line, from `distance_km()` in `geo/distance.py`. Afterwards, a loaded
site's distance to an area is its road km, read from the database, and only a site that someone added is measured in
a straight line. For each change, this says what has to be true afterwards, not how to write it.

## Has to change

| | Today | Afterwards |
| --- | --- | --- |
| 1 | An access area is `{id, population, location}` (`areas/query.py`) | It also has `pharmacy_km`, the road km to its nearest pharmacy or `None`, and `candidate_km`, the road km of the nearer candidate sites by their point. Both come from `road_km`, and both are for the access code only: the API's answers leave them out, as they are today. An area without its record there means that the road km weren't loaded: the request fails with an error that names the area, instead of showing the area without access |
| 2 | Providers are the loaded vaccination sites and the account's own, within reach of the county (`get_access_providers()`) | Only the account's own. The loaded ones are in each area's `pharmacy_km` |
| 3 | A candidate site is `{id, capacity, location, name, address}` | It also says whether it's someone's own, with the field `owner` that the database already has |
| 4 | `area_has_access()`: an active provider within the radius | `pharmacy_km` is at most the radius, or an active site of the account's own is, in a straight line |
| 5 | The coverage matrix and `candidate_coverage()`: areas within the radius in a straight line | A loaded candidate site reaches an underserved area when its point is in the area's `candidate_km` with at most the radius. An own one, in a straight line, as today |
| 6 | The cache key: ids, points and the radius (`access/cache.py`) | Also each area's `pharmacy_km` and `candidate_km`, so that loading new road km can't bring back an old matrix |
| 7 | The radius goes up to 20,037 km, `MAX_DISTANCE_KM` (`check_radius()`, `radius_arg()` in `server/area_endpoints.py`) | Up to `MAX_ROAD_KM`, 25, a new constant next to `DEFAULT_RADIUS_KM` in `access/validation.py`. A campaign with a bigger one is refused with the reason, when it's saved and when it's optimized. `MAX_DISTANCE_KM` in `geo/distance.py` goes, once nothing reads it |
| 8 | The campaign form's radius has no top (`campaigns/form.py`) | Its field has `MAX_ROAD_KM` as its highest value, under the form's own name for it, `HI_VAL` in `examples/form_filler.py`, so the browser can check it too |
| 9 | `GET /areas/<id>/access` lists every vaccination site in range, nearest first | It lists the nearest pharmacy by road, if it's in range, and the account's own sites in range. Its description says so |
| 10 | `GET /areas/<id>/nearest-provider` gives the nearest active site in a straight line, at any distance | The nearest by road within 25 km, or an own site in a straight line if that's nearer. With none, `provider_id` and `distance_km` are `null`, and the answer is still 200 |
| 11 | `make load_data` loads five collections | Also `road_km`, first, so that a state that's on without its road km stops it before anything changes ([storage.md](storage.md#loading)) |
| 12 | `make all_tests` runs 15 folders | Also `roads` |
| 13 | `data/state_checks.py` checks the areas and sites of a state | Also its road km, if it has a file: the checks of [checks.md](checks.md). A state that's on must have one |
| 14 | The API's description of the areas says "in range" | It says "within the radius by road" |
| 15 | A unit's route measures its legs in a straight line (`_route()` in `deployments/route.py`) | It asks Google's Routes API for them, in the order of today, with the key `GOOGLE_MAPS_API_KEY` from the API's settings, and keeps the straight lines when Google can't answer ([routes.md](routes.md)) |
| 16 | A route's visit and unit have `distance_km`, in a straight line (`server/deployment_endpoints.py`) | `distance_km` is by road when the unit's new `by_road` is true. A visit also has `drive_minutes`. When `by_road` is false, `fallback` says why |
| 17 | The API's settings | Also `GOOGLE_MAPS_API_KEY`, read only by the route's code, never sent to a page. Without it, routes are straight lines |

The pharmacy's ID in numbers 9 and 10 is that of the loaded vaccination site at the kept point. If two are at the same
point, the one with the smaller ID.

### Why only own sites are providers now

A loaded pharmacy matters to an area only as its nearest, and that's in `pharmacy_km` already. Passing the 2,595
pharmacies around Los Angeles to the access code would do nothing but slow it down. An own vaccination site is still
measured, since it's added after the build.

## Stays as it is

| What | Why it's fine |
| --- | --- |
| The optimizer's method: the greedy pick, the dose split, the metrics | It reads a coverage matrix and a baseline, whatever made them |
| Routing's rules: who goes where, and the order of stops | They stay in a straight line. Only the legs are measured by road afterwards ([routes.md](routes.md)) |
| `geo/distance.py` | Own sites, routes and the place checks still use it |
| The collections of the places, and their loaders | `road_km` is new. Nothing else changes in the database |
| The API's addresses | Only the meaning of two answers changes, as above |
| What a person may add | Sites can still be added anywhere in a county. They're measured in a straight line |

## Speed

The access code looks road km up instead of working distances out, so it gets quicker. Today a coverage matrix
measures each candidate site against each area without access. By road it only looks at the few candidate sites that
each area keeps.

## Tests

- **`roads/`**: the loader against the file, read again in the test, and the rules of the build step with a stand-in
  for the engine: what's kept, the straight line as the least, the order of the batches, the box. One test asks the
  real engine about a small network of roads written in the test. It runs where the engine is installed, so in the
  run's own Python, and is skipped elsewhere, as on GitHub. The file's own checks are in `data/state_checks.py`.
- **`access/`**: `access/tests/conftest.py` gives its seven areas road km, typed in as inputs. The expected results
  follow from them, as the worked example in `docs/access_algorithm.md` shows, and that example is extended with the
  road km. `access/benchmark.py` keeps timing the straight-line way, which own sites still use: its made-up sites get
  an owner.
- **`deployments/tests/test_optimize.py`** works out the picks again from MongoDB. It does that by road too, from
  `road_km`, in its own way, not by calling `access/`.
- **`server/`**: the areas, the access report, the nearest site and the coverage, with the expected values read from
  `road_km` in the test database.
- Tests that load New York's areas load its road km too, from the same files. Nothing reads the web.
- **Routes:** a stand-in for Google answers what each test gives it. The tests never have the key, so none can reach
  Google: the legs by road, no key, a 429, another error, no answer in time, too few legs, and a route that takes two
  requests.

## Docs to bring up to date afterwards

`README.md` (what it measures, the limits), `ARCHITECTURE.md` (from access to a plan, decisions, limits),
`docs/access_model.md` (distance), `docs/access_contract.md` (the area, provider and candidate), `docs/access_algorithm.md`
(the example with road km), `docs/routing.md` (a route's legs by road from Google, or straight lines when it can't answer),
`docs/data/geospatial_design.md` (the new collection), and the wiki pages that the change touches, with a new page for
`roads/`.
