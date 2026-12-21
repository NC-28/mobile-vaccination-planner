---
sources: data/, geo/
checked: 377cb41
---

# Data and geo

`data/db_connect.py` is the only code that talks to MongoDB: it connects, reads and writes, answers nearest and radius queries, and loads source files into a collection. `data/checks.py` has the field checks that several packages share. `geo/` makes, checks and measures GeoJSON points. What the documents mean is left to the packages that store them. The conventions, collections, queries and loading rules are in [Geospatial data design](../../docs/data/geospatial_design.md), and the collections' owners and links in [data model](../data-model.md).

## Files

- `data/db_connect.py`
  - Connection: `connect_db()` sets the module's `client`. The decorator `require_db` calls it, so every function connects on first use.
  - Writes: `create()`, `create_many()`, `update()` (a `$set`, returning pymongo's result), `delete()` (one doc, returning the count), `delete_many()`, `drop()`.
  - Reads: `read()` (a list, without `_id` unless `no_id=False`), `read_one()` (`_id` as text, or `None`), `count()`, `read_distinct()`, `read_dict()`. `get_collection()` and `fetch_all_as_dict()` have no caller in the app.
  - `id_filter()` turns a text id into a filter, which matches nothing for text that isn't an ObjectId. `convert_mongo_id()` makes `_id` text.
  - Geo: `create_geo_index()` makes the 2dsphere index on `location`. `read_within()` returns the docs within a radius in km, nearest first, and `read_nearest()` one doc or `None`.
  - `load_docs()` makes a collection the same as a list of docs, and makes the index on a field that its `index` names.
  - Names: `SE_DB`, `TEST_DB`, `MONGO_ID`, `LOCATION`, `LOCAL`, `CLOUD`, `MONGO_URI`, `DuplicateError`, and the texts `NO_DOCS`, `SAME_ID`, `NOT_STORABLE`.
- `data/checks.py`: `check_fields()`, `check_hours()`, `check_date()`, and `DAYS`, `START`, `END`, `WEEK`, `MAX_TEXT`.
- `data/state_checks.py`: the data checks of each state, numbered as in [checks.md](../../plans/usa_data/checks.md), run by `make check_data` or `python -m data.state_checks [codes]`. `check_state()` runs them for one state, `main()` prints a row for each state with its candidate sites by kind for check 8, the totals, and what's wrong, and returns 1 if anything is. Check 1 is `areas_add_up()`. It checks the states of `read_covered_states()` in `states/load.py`, which leaves out Puerto Rico.
- `geo/points.py`: `make_point(lat, lon)`, `to_lat_lon()`, `validate_point()`, `POINT`.
- `geo/distance.py`: `distance_km()`, `haversine_km()`, `km_to_meters()`, `EARTH_RADIUS_KM`, `MAX_DISTANCE_KM`, and for many points: `nearest()`, which wants them sorted by `latitude()`, and `within_km()`.
- `data/corrections.csv` isn't code: the positions of pharmacies corrected by hand, each with the page it comes from, which the pharmacy build step applies last. See [places](places.md).
- `data/bkup/demo.json` isn't code: it's the sample campaign. See [deployments](deployments.md).

## How it connects

- Callers import it as `dbc`: the query.py and load.py of the packages, `security/accounts.py`, `security/owners.py`, `campaigns/form.py`, `deployments/optimize.py`, `deployments/route.py` and `deployments/demo.py`. `server/` uses only `dbc.LOCATION`, and `routing/unit_assignment.py` imports `LOCATION`.
- `read_within()` and `read_nearest()` are called only by `vaccination_sites/query.py`. `load_docs()` is called by the five loaders: see [data load flow](../flows/data-load.md).
- `data/state_checks.py` reads files only, through `read_covered_states()`, `read_counties()`, `tract_file()`, `read_areas()` and the pharmacy file `BUILT_FILE` of `vaccination_sites/build.py`, whose column names it imports, and never the database. Checks 2, 3, 5, 6 and 7 are `pharmacy_checks()`. Check 7 looks for a name that starts with `CLOSED_CHAIN` or with `ECKERD`, the legal name of that chain's Eckerd stores. A store goes by its legal name when it has no shop name, or when its newest one starts with `CLOSED_CHAIN`. The counties without a pharmacy, for check 11, are printed after what's wrong, but don't fail a state. Checks 9 and 10 are `candidate_checks()`, on the sites of `read_candidates()` of the states with an area file: check 9 counts `COUNTED_KINDS`, passes the three counties of `WITHOUT_SITE` and says `NO_SITE` of any other without one, and check 10 wants each site within `MAX_KM_FROM_COUNTY` of an area of its county.
- `data/checks.py` is used where the checks run, in the query.py of `campaigns/`, `vaccination_sites/`, `candidate_sites/` and `mobile_units/`, and by `deployments/optimize.py`, `routing/schedule.py` and the endpoint files.
- `geo/` imports nothing from the app. `access/`, `routing/`, `deployments/`, `mobile_units/`, the site packages, the loaders and `server/` use it.
- Every collection function takes `db`, which is `SE_DB` unless a test passes `TEST_DB`.

## Rules it keeps

- Only `data/db_connect.py` makes a client. But callers pass MongoDB's filter words, such as `$in`, and read pymongo's results, such as `matched_count` and `inserted_id`. Another database would mean changing those callers too.
- Saving only what nobody changed meanwhile: `_save()` in `campaigns/query.py`, both `update_site()` and `_count_try()` in `security/accounts.py` pass the whole doc as they read it as the filter of `update()`, then look at `matched_count`. So `update()` must keep returning pymongo's result.
- `connect_db()` reads `CLOUD_MONGO` and `MONGO_URI` with `.strip()`. A .env written on Windows ends each value with a carriage return, and without it `CLOUD_MONGO` would quietly fall back to local. Strip any new setting the same way. Cloud mode without `MONGO_URI` raises `ValueError`, and the log names only the host, never the password.
- `check_storable` wraps `create()` and `update()`: a value MongoDB can't hold, such as a number over 2^63-1 or a null byte in a field name, becomes a `ValueError`. Other errors, such as a repeated `_id`, pass through. `create_many()` isn't wrapped.
- `load_docs()` compares docs as sorted JSON and writes only what differs. It counts docs that are the same in every field, so copies stay copies. It refuses two docs with one `_id` (`SAME_ID`) and an empty list (`NO_DOCS`) before it changes anything. The first doc decides whether the docs bring their own `_id`.
- `check_fields()` refuses missing and unknown fields (except the `optional` ones) and text over `MAX_TEXT`. Call it before a value goes into a query, since a dict would run as part of the query.
- `check_date()` takes only a YYYY-MM-DD that comes back the same from `isoformat()`, since Python also reads 20270111 and 2027-W02-1. `check_hours()` needs days, a start and an end, no day twice, times as HH:MM, and the start before the end.
- `geo/points.py` turns `(lat, lon)` into a GeoJSON point and back. `candidate_sites/load.py` also takes a source's `[lon, lat]` apart by hand. `validate_point()` refuses extra fields, booleans and values out of range.
- `MAX_DISTANCE_KM`, half the way round the Earth, is the largest radius the API takes. `frontend/src/pages/MapPage.jsx` copies it as `MOST_KM`.

## Tests

- `data/tests/test_db_connect.py`, on `TEST_DB`: cloud mode with a patched client, connecting on first read, the read and write functions, `id_filter()`, values MongoDB can't store, and `load_docs()` (writes only what differs, ids stay, the index, copies, a load that breaks off, no docs, one `_id` twice, and a reader never missing a doc that stays). Expected values for the geo reads come from `geo/distance.py`.
- `data/tests/test_loaders.py` loads the real raw files with the five loaders, the site loaders for `TEST_STATES` only, and expects what each `read_*()` returns. A lookup by county in areas and sites reads its index, as MongoDB's `explain()` shows. Loading twice changes nothing, and ids stay, since results and opening hours go by them.
- `data/tests/test_checks.py`: text length, `WEEK` against Python's calendar, every set of days, every minute of the day, and bad formats.
- `data/tests/test_state_checks.py`: check 1 on the area files of `TEST_STATES` and the county file, on a copy with one person less, and a state without its file; checks 2, 3, 5, 6 and 7 on rows typed in, each with one fault; checks 9 and 10 on sites typed in on Delaware's counties. The checks of every state run in `make check_data`, not in the tests.
- `geo/tests/test_distance.py` compares `geo/distance.py` with MongoDB's own `$geoNear`, and `nearest()` with measuring every point. `geo/tests/test_points.py` covers the point functions.

## Traps

- Tests choose the database with `db=dbc.TEST_DB`. Code that forgets to pass `db` writes to `SE_DB`. `endpoints_use_test_db` in `server/tests/conftest.py` swaps `dbc.client` for a plain dict that maps both names to the test database. That works only because every function uses `client[db][collection]`: a new function that calls a method on the client itself would break the endpoint tests or reach the real database.
- Every test run uses `TEST_DB`, so two at once break each other.
- `common.mk` sets `CLOUD_MONGO` to 0 for every make target, so `make load_data` and `make all_tests` use the local MongoDB unless `CLOUD_MONGO=1` is on the make line.
- The API connects on its first read or write, so its log says which database it uses only after that.
- Sites have ids made by MongoDB and are compared by content, so a site whose source row changed gets a new `_id`. That's why results keep each chosen site's name, address and location.
- `read_within()` and `read_nearest()` fail without the 2dsphere index, which `load_docs()` makes.
- `read()` drops `_id` by default. Pass `no_id=False` when the caller needs it.

## To change it

- A new collection: a load.py that calls `load_docs()` and a query.py that uses `dbc`, with `LOCATION` for the point and constants for the field names. Add its loader to `LOADERS` in `data/tests/test_loaders.py`.
- A check two packages need: `data/checks.py`, with a test in `data/tests/test_checks.py` and the rule in [Validation](../../docs/data/geospatial_design.md#validation).
- A new setting for connecting: read it in `connect_db()` with `.strip()`, and add it to `.env.example`.
- Distances: keep km in every argument, and change to meters only at the MongoDB call. A change to `EARTH_RADIUS_KM` changes `MAX_DISTANCE_KM`, so `MOST_KM` too.
