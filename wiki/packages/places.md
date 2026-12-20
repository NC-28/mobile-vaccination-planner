---
sources: states/, counties/, areas/, vaccination_sites/, candidate_sites/, docs/data/geospatial_design.md
checked: b96c7be
---

# Places: states, counties, areas, vaccination sites, candidate sites

These five packages hold the geography the rest of the app reads: one MongoDB collection each, with its raw files, a loader and queries. They don't work out access, plans or routes: `access/`, `deployments/` and `server/` do that with what they return.

The rules are in [Geospatial Data Design](../../docs/data/geospatial_design.md): the sources and scope, the [Collections](../../docs/data/geospatial_design.md#collections) and their fields, the [Queries](../../docs/data/geospatial_design.md#queries), what the optimizer reads ([Data for access and optimization](../../docs/data/geospatial_design.md#data-for-access-and-optimization)), [Loading](../../docs/data/geospatial_design.md#loading), and [Validation](../../docs/data/geospatial_design.md#validation), with the reasons a pharmacy row is skipped and the strip across the state line. Each package's README says where its files came from. This page covers how the code holds together.

## Files

Every package has the same shape: raw_data/ with the downloads, load.py, query.py, tests/, and a makefile.

| Package | Collection, `_id` | Loader | Queries |
| --- | --- | --- | --- |
| `states/` | `states`, FIPS | `read_states()`, `load_states()` | `get_states()` |
| `counties/` | `counties`, 5-digit FIPS | `read_counties()`, `load_counties()` | `get_counties(state_fips)`, and `MAX_KM_FROM_COUNTY` |
| `areas/` | `areas`, tract GEOID | `read_areas()`, `load_areas()`, `tract_name()`, `read_states_on()`, `tract_file()` | `get_areas()`, `get_access_areas()`, `get_access_area()` |
| `vaccination_sites/` | `vaccination_sites`, made by MongoDB | `read_sites()`, `load_sites()`, `county_key()` | add, update, delete, `check_site()`, `get_access_providers()`, `get_providers_within()`, `get_nearest_provider()` |
| `candidate_sites/` | `candidate_sites`, made by MongoDB | `read_buildings()`, `read_candidates()`, `load_candidates()` | add, update, delete, `get_hours()`, `get_access_candidates()` |

- Each loader has `read_*()`, which only reads files and returns documents, and `load_*()`, which writes them. Tests and other loaders call `read_*()` to get the loaded data without a database.
- `areas/raw_data/` has the tract file of every state and DC, but `areas/states_on.txt` says which are loaded, one code on each line. `read_areas()` with no files reads only those states. A caller that needs another state passes its file, `tract_file(code)`. A code without a file raises `ValueError` (`NO_FILE`).
- `vaccination_sites/build.py` is a build step, not a loader: `python -m vaccination_sites.build --cache <folder>` reads Medicare's drug plan networks and the provider registry from the web, as streams with HTTP ranges, applies the rules of [pharmacies.md](../../plans/usa_data/pharmacies.md), and writes the list of open pharmacies into the cache folder. Then it finds where each one is, by the rules of [coordinates.md](../../plans/usa_data/coordinates.md), and writes `vaccination_sites/built_data/pharmacies.csv`, `BUILT_FILE`: `census_answers()` sends the addresses to the Census Geocoder 5,000 at a time, `supplier_positions()` reads Medicare's supplier list a page at a time, `mapped_pharmacies()` asks Overpass for the mapped pharmacies of each state, `settle()` decides when the Census and the supplier list are over 1 km apart, `osm_search()` asks OpenStreetMap's search for the rest, `correct()` applies `data/corrections.csv`, and `add_counties()` gives each one its county. What it read stays in the cache, a whole file at a time: each drug plan part, named after the drug plan file, the registry's two files, named after the registry file and the drug plan file, since the rows kept depend on both, every answer of the Census and of the search, each page of the supplier list, and each state's mapped pharmacies. A second run downloads only CMS's catalog, the registry's page, the supplier list's count and the drug plan zip's directory again: one request for its end, one for the directory, and one for each member's header. It stops by itself after `TIME_LIMIT`, with the exit code `STOPPED`, and goes on with the first file it hasn't read. A file it stopped in is read again from its start: a compressed stream can't go on in the middle without saving the file, which it never does. The registry's main file is 1.1 GB, so a connection slower than about 2 MB a second never finishes it within one run. Reading it took one to three minutes. The Census takes about a minute a batch, and Overpass and the search get one request every 30 seconds and every second, so a whole build from an empty cache takes about 17 runs: 6 for the Census, 6 for Overpass and 5 for the search. For a refresh, delete the supplier list's pages, the mapped pharmacies and their `.tries` files from the cache, since they have no version in their names. The answers of the Census and the search stay, since they're kept by what was sent, but `NOMINATIM_MOST` counts them. It needs the internet, so `make load_data` never runs it, and the loader doesn't read its file yet.
- `LATER` in `states/load.py` holds the states outside the data of the 50 states and DC: Puerto Rico. `read_covered_states()` returns the others, for the build step and `data/state_checks.py`.
- States are the rows of `states/raw_data/states.csv`, each with its FIPS from `states/raw_data/census_states.txt`, joined by name in `states/load.py`, never by editing a file.
- `candidate_sites/raw_data/extract_community_centres.py` is the only script in a raw_data/ folder. It made `candidate_sites/raw_data/osm_community_centres.geojson`, keeping only `KEPT_TAGS`, since the other tags held emails and phone numbers. It needs osmium, which the app doesn't use.

## How it connects

- `make load_data` runs the loaders in the order states, counties, areas, vaccination sites, candidate sites. The order doesn't matter to the database: the site loaders call `read_states()`, `read_counties()` and `read_areas()` on the raw files, not on the collections. `candidate_sites/load.py` also imports `county_key()` from `vaccination_sites/load.py`. All loaders write through `load_docs()` in `data/db_connect.py`. See [data load flow](../flows/data-load.md).
- `server/area_endpoints.py` uses `get_states()`, `get_counties()`, `get_access_areas()`, `get_access_providers()`, `get_access_area()`, `get_providers_within()` and `get_nearest_provider()`. `server/site_endpoints.py` uses the add, read, update and delete functions of both site packages. See [server](server.md).
- `deployments/optimize.py` calls the three `get_access_*()` functions and hands their plain dicts to `access/`. `deployments/route.py` calls `get_hours()`. `campaigns/form.py` reads `DEFAULT_CAPACITY` and the `areas` collection. `mobile_units/query.py` reads `counties` through `counties/query.py`.
- `vaccination_sites/query.py` reads `counties` and `areas`. `candidate_sites/query.py` reuses its `check_site()`, `TEXT_FIELDS` and `MAX_OWN_SITES`, and has its own copy of the update logic. Both use `add()` and `seen_by()` from `security/owners.py` ([security](security.md)), and call `access.cache.clear()` after each add, update and delete.

## Rules it keeps

- The two site loaders pass `owned_by(None)` to `load_docs()`, so it compares and deletes only documents without an owner. People's own sites keep their ids.
- Loaded candidate sites get `DEFAULT_CAPACITY` from `candidate_sites/query.py`. A person's own candidate site has the capacity they give it. Loaded pharmacies get `DEFAULT_CAPACITY` from `vaccination_sites/load.py`, which nothing reads.
- An out-of-state pharmacy gets the nearest county of its own state, which has no areas, so New York areas find it only by distance.
- `update_site()` is a compare and swap: it reads the site, checks the whole changed site, and saves only if the stored one is still as it was read (`matched_count`). If not, it reads and checks again. The stored `owner` is taken out before the check, or every edit by an owner would fail as an unknown field.
- An own site is checked by `_check()`, which raises `ValueError` with the reason. A vaccination site must be near its county's point, a candidate site near some area of its county, since long counties have real sites far from the center. Both use `MAX_KM_FROM_COUNTY`.
- `add()` counts an account's sites after storing, against `MAX_OWN_SITES` for each kind.

## Tests

Each package's tests/conftest.py loads into the test database and drops it after. See [testing](../testing.md).

- States, counties and areas: their tests compare the documents with the Census rows read from raw_data/ (every row, FIPS matched), and the queries with the same files and the contract in `docs/access_contract.md`. `areas/tests/test_load.py` reads the files of `TEST_STATES` only (New York, Connecticut, Nevada, Maryland and DC), and turns states on and off in a list of its own, not in `areas/states_on.txt`. Whether every county's areas add up is check 1 of `data/state_checks.py`, which `make check_data` runs for every state.
- `vaccination_sites/tests/test_load.py`: the expected sites and skips come from the raw listing. Location and border skips are checked with MongoDB's own distances. `test_listing_counties_match_census_counties` catches a county name that matches nothing.
- `vaccination_sites/tests/test_build.py`: each rule on rows typed in with the registry's real column names, the check digit, the name and address, one for each shop, the order of shop names, the rule for disagreements, which answers of the search count, the Census's state, the same address, an address the Census didn't answer, the corrections, the county, the pause between requests, the same street, two places with one key, Overpass's next try and a state that goes without, and every row of the real file and of `data/corrections.csv`. Nothing in it reads the web.
- `vaccination_sites/tests/test_query.py`: `get_access_providers()` against MongoDB's radius query, `get_nearest_provider()` against `distance_km()`, own sites by owner, the limit, the cache clearing, and edits made at the same moment, with a `meanwhile` fixture.
- `candidate_sites/tests/test_load.py`: every .geojson file in raw_data/ must be one the loader names, and the community centers file may hold only the tags the loader reads, from `KEPT_TAGS` in the script, which the test reads but doesn't run.
- `data/tests/test_loaders.py` checks that loading twice changes nothing.

## Traps

- A pharmacy can have several shop names in the registry, and old ones stay. Its name is the newest, by `Created Date`, and of names from one date the one that sorts last, so the file's order doesn't matter. An empty shop name counts as none: one pharmacy has only that. Stores that Walgreens took over from Rite Aid still list "Rite Aid" names, so a name that starts with `CLOSED_CHAIN` gives way to the legal name. `CLOSED_CHAIN` is in `vaccination_sites/build.py`, and `vaccination_sites/load.py` imports it.
- The build step finds the registry's rows by the ID at the start of each line, before it parses them as CSV, which keeps reading 10 million rows quick. A file whose lines don't start with the quoted ID would match nothing.
- The build step refuses an answer that isn't the range of bytes it asked for, since a whole drug plan file is 2.3 GB.
- Near a state line, the nearest area's center can be across it. So when the county from the nearest area is in another state than the address, `census_county()` asks the Census Geocoder which county the point is in. The answer of OpenStreetMap's search must be in the address's state too, since town names repeat across states.
- OpenStreetMap's search finds no street with a suite or unit in it, so `UNIT` is cut off what it's sent. The answer is kept under what was sent.
- `data/state_checks.py` reads the file's columns by the names in `vaccination_sites/build.py`, such as `COUNTY` and `UNSURE`, and `DECIDE_KM` from there too.
- The county comes from the Census's answer only where the position is the Census's too, as `located_by` says. A supplier list's or a correction's position gets the county of its nearest area.
- An answer of OpenStreetMap's search counts only on the address's street: `same_street()` wants a word of the street's name, without its unit and outside `NOT_NAMES`, in the answer's road; a street of only such words, as East Blvd, needs the same words as the road, but for `STREET_TYPES`, with a direction's letters read as the word that `DIRECTION_WORDS` gives, since the search writes them out: S State St is South State Street. `address_key()` is the same address of the supplier list: the house number, the ZIP code and the first word after the number, without stops, so "N." is "N" but "N" and "S" Highland Ave differ. Where one key has two places over `SAME_KM` apart, such as the same number on two streets that start with N, `by_address()` gives it no point. Writing directions in letters everywhere, or skipping them, was tried and lost right matches, such as "NORTHWEST FWY" and "NORTHWEST FRWY", so only that fallback reads them alike, and `DIRECTIONS` keeps NORTHWEST out of `NOT_NAMES`.
- Overpass answers a query that ran out of time with a `remark` and what it had found so far. The build takes that as a failed try, not as the state's mapped pharmacies, and so is an answer cut off. The failed tries of a state are counted in a `.tries` file in the cache, so the next run goes on with the next try, and after four on each server the state goes without. The file goes once the state is read.
- A correction whose `why` is a page of OpenStreetMap is `located_by` `openstreetmap`, for its license, and any other `by_hand`. So `why` names where the position comes from. A `change` other than `move` or `leave out` stops the build.
- Where the supplier list's point lands in another town that has a mapped pharmacy, the rule for disagreements takes it, in a city or not. Five such positions, where the Census had matched the address exactly, were corrected by hand. See [coordinates.md](../../plans/usa_data/coordinates.md#when-two-tools-disagree).
- `candidate_sites/load.py` finds a building's nearest area with `nearest()` of `geo/distance.py`, as the build step does.
- The counts are typed in `README.md`, in `SOURCES` in `frontend/src/pages/DataPage.jsx`, and in `frontend/src/pages/DataPage.test.jsx`, which checks that they agree. Nothing compares them with the raw files, so new data with old counts fails nothing. `candidate_sites/README.md` types counts too.
- Two loaded pharmacies can be the same in every stored field. Sites have no `_id` in the loaded docs, so `load_docs()` counts copies instead of comparing sets. Don't remove copies by content.
- County names differ by source: `county_key()` in `vaccination_sites/load.py` and in `candidate_sites/load.py` matches spellings like "St. Lawrence" and "SAINT LAWRENCE". A pharmacy whose county matches nothing is skipped as a bad location. A candidate site whose county matches nothing raises `ValueError`.
- The pharmacy loader skips rows it can't use, so a changed value drops rows without an error. `main()` prints the counts by reason: read them.
- `get_access_providers()` returns more than the radius needs, since it searches around the county. The access code does the exact check.
- `get_nearest_provider()` ignores the radius and inactive sites. `get_providers_within()` includes inactive ones.
- `get_hours()` leaves out sites with no hours or no such id, so callers use `.get()`.
- Turning a state on also changes which out-of-state pharmacies are near an area, so the pharmacy load changes too.
- `read_areas()` with no files means the states that are on, and the other loaders and many tests call it that way. Only `data/state_checks.py` reads every state.
- `TEXT_FIELDS` is in `vaccination_sites/query.py`, and `check_site()` applies it to candidate sites too. A text field only candidate sites have can't go there, since the vaccination site checks would raise `KeyError`.
- The two query.py files hold separate copies of `update_site()`, `delete_site()`, `get_sites()` and `get_site()`. A fix in one goes in the other.
- `frontend/src/limits.test.js` reads the lines that set `MAX_OWN_SITES` and `DEFAULT_CAPACITY` with a pattern, so keep each a plain assignment.

## To change it

- Turning a state on or off: its code in `areas/states_on.txt`, then `make load_data`. Off deletes its areas, so campaigns in its counties can't be planned anymore. Run `make check_data` before turning one on.
- New or changed raw data: put the file in the package's raw_data/ as downloaded, with its source and date in the package's README. For a candidate site file, add its name to `NYSED_FILES`, `USGS_TOWN_HALLS` or `OSM_COMMUNITY_CENTRES`. Then update the typed counts and run the loaders.
- A new site field: its constant, `FIELDS`, the check in `_check()`, the loader, the models in `server/site_endpoints.py`, `docs/data/geospatial_design.md` and the frontend form. For candidate sites, `OPTIONAL_FIELDS` if it may be missing.
- A new site type: `SITE_TYPES` in `candidate_sites/query.py`, which the API's enum reads, the loader, and the labels in `SITE_TYPES` in `frontend/src/pages/SitesPage.jsx`.
- A limit or distance: the named constant, `MAX_KM_FROM_COUNTY`, `BORDER_KM`, `MAX_OWN_SITES` or `DEFAULT_CAPACITY`, and its copies: `frontend/src/limits.js` for the last two, and the numbers the docs state.
- What the optimizer reads: the `get_access_*()` functions return the dicts of `docs/access_contract.md`. Change the contract, `access/` and these together.
