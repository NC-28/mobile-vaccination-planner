# Geospatial Data Design

Owner: Person 1, Geospatial Data (Module A in ARCHITECTURE.md)

This module stores the project's geographic data in MongoDB and provides the
queries the rest of the app uses. Only `data/db_connect.py` talks to MongoDB.

## Scope

- State: New York (FIPS `"36"`).
- Population areas: 2020 census tracts.
- Populations are 2020 Census counts, the latest full count. Newer yearly
  figures are only survey estimates.
- Loaded data:
  - all states and all US counties
  - every New York tract
  - every New York vaccination site, plus sites in neighboring states within
    10 km of a New York area, so areas near the state line can count them
  - every New York public library, public school, college, town hall and
    named community centre as a candidate site
- Demo county: Broome (FIPS `"36007"`), the city of Binghamton and its
  rural surroundings. It was picked by running the access code and the
  optimizer on every New York county at the default radius. In New York City,
  Nassau and Rockland every resident already has a pharmacy within 5 km, so
  the optimizer has nothing to add. Broome is mid-sized, has a real gap
  outside the city, has many candidate sites that reach it, and gains clearly
  more coverage with each extra site.
- The areas loader loads every Census tract file in `areas/raw_data/`, so
  adding a state means adding its file.
- Campaigns with a service radius above 10 km would need a wider border strip.

## Packages

| Package | Contents |
| --- | --- |
| `data/` | `db_connect.py`: connection, CRUD, 2dsphere indexes, nearest and radius queries |
| `geo/` | GeoJSON points, coordinate validation, distance, unit conversion. Shared by every package. |
| `states/`, `counties/`, `areas/`, `vaccination_sites/`, `candidate_sites/` | One per collection: `raw_data/` (downloaded files), `load.py`, `query.py`, `tests/`, `makefile` |

## Conventions

- **Coordinates:** GeoJSON points, `{"type": "Point", "coordinates": [lon, lat]}`.
  Longitude comes first.
- **Distances:** kilometers in every function argument and JSON field
  (`radius_km`). Converted to meters only inside `db_connect` for MongoDB.
- **Default service radius:** 5 km.
- **Earth radius:** 6378.1 km, the value MongoDB uses, so distances calculated
  in Python and in MongoDB agree.
- **IDs:** returned as a string `id`. `_id` never leaves the data layer.
  States, counties and areas use their Census GEOID as `_id`. Sites use
  MongoDB-generated IDs.
- **FIPS codes and GEOIDs:** zero-padded strings, never integers: `"36"`
  (state), 5 digits (county), 11 digits (tract).
- **Field names:** snake_case. Every area and site records `state_fips` and
  `county_fips`; every county records `state_fips` and its own `fips`.

## Collections

| Collection | Fields | Source |
| --- | --- | --- |
| `states` | `code`, `name`, `fips`, `location` | `states/raw_data/states.csv`, with FIPS codes from the Census 2020 Centers of Population state file |
| `counties` | `fips`, `name`, `state_fips`, `population`, `location` | Census 2020 Centers of Population, county file |
| `areas` | `geoid`, `name`, `state_fips`, `county_fips`, `population`, `target_population`, `location` | Census 2020 Centers of Population, New York tract file |
| `vaccination_sites` | `name`, `address`, `state_fips`, `county_fips`, `location`, `capacity`, `active` | NYS Medicaid Enrolled Provider Listing (health.data.ny.gov), retail pharmacy rows |
| `candidate_sites` | `name`, `address`, `site_type`, `state_fips`, `county_fips`, `location`, `capacity`, `availability` | NYS Education Department libraries, colleges and public schools; USGS town halls; OpenStreetMap community centres (see `candidate_sites/README.md`) |

Retail pharmacies stand in for existing vaccination sites. The Medicaid
listing is updated weekly and gives each pharmacy's street address and location.

A site that a person added through the app also has an `owner`, their username. The
loaded ones have none. The same goes for both kinds of sites.

Field meanings:

- `location` (counties, areas): the center of population, where residents
  actually live, not the geographic center.
- `population`: total residents in the 2020 Census.
- `target_population`: the people a campaign aims to reach. Equal to
  `population` for the MVP.
- `site_type` (candidate sites): `library`, `college`, `school`, `town_hall`
  or `community_center`.
- `capacity` (candidate sites): the most doses the site can give over a whole
  campaign. One mobile clinic day: 250 doses, FEMA's figure for a mobile
  clinic, the same for every site type.
- `capacity` (vaccination sites): a default value. The optimizer doesn't use it.
- `active`: whether an existing site is open. Defaults to `true`.
- `availability`: the days and hours a candidate site can host a clinic, for
  example `{"days": ["Mon", "Wed", "Sat"], "start": "09:00", "end": "17:00"}`.
  The days are `Mon` to `Sun`, and the times `00:00` to `23:59`. Setting it to
  `null` clears it. A mobile unit's `operating_window` has the same format.

`capacity`, `active` and `availability` aren't in any public dataset. The
vaccination site loader sets `active` to `true` and `capacity` to the default.
The candidate site loader sets `capacity` to 250 and leaves `availability`
out until a planner sets it.

## Queries

`data/db_connect.py` has the general functions: create a 2dsphere index, find
the document nearest a point (`read_nearest`), find every document within a
radius (`read_within`), and turn a string `id` into a filter (`id_filter`).

The `vaccination_sites` and `candidate_sites` packages' `query.py` files have
CRUD functions (`get_sites`, `get_site`, `add_site`, `update_site`,
`delete_site`), which take and return the string `id`. `get_site` returns
`None`, and `update_site` and `delete_site` return `False`, when no site has
that `id`, so the API should answer 404.

Each package's `query.py` also has these lookups:

| Query | Function | Used by |
| --- | --- | --- |
| Counties in a state | `counties.get_counties` | `GET /states/<code>/counties` |
| Areas in a county | `areas.get_areas`, `areas.get_access_areas` | `GET /areas`, data for access and optimization |
| One area by GEOID | `areas.get_access_area` | `GET /areas/<id>/access`, `GET /areas/<id>/nearest-provider` |
| Vaccination sites within reach of a county | `vaccination_sites.get_access_providers` | Data for access and optimization |
| Vaccination sites within a radius of a point | `vaccination_sites.get_providers_within` | `GET /areas/<id>/access` |
| The nearest active vaccination site to a point, at any distance | `vaccination_sites.get_nearest_provider` | `GET /areas/<id>/nearest-provider` |
| The opening hours of some candidate sites | `candidate_sites.get_hours` | `GET /deployments/<id>/route` |
| Candidate sites in a county | `candidate_sites.get_sites`, `candidate_sites.get_access_candidates` | `GET /candidate-sites`, data for access and optimization |

`get_states()` returns states keyed by state code, so `GET /states` keeps its
current response shape.

The access calculations run in the `access` package, on the data below:
`area_access` for `GET /areas/<id>/access`, `nearest_provider` for
`GET /areas/<id>/nearest-provider`, and `coverage_matrix` for candidate
coverage.

## Data for access and optimization

Bulk reads return one county's data as plain dicts in the format of
`docs/access_contract.md`, so the access and optimizer code never touches
MongoDB:

- areas (`get_access_areas`): every area in the county, as
  `{id, population, location}`, with `population` taken from
  `target_population`
- providers (`get_access_providers`): every vaccination site within reach of
  the county, as `{id, active, location}`. One radius query around the
  county's center, wide enough to cover all its areas plus the service radius,
  finds them, including sites in neighboring counties and states. Extra sites
  in that circle don't change any result, because the access code checks each
  area's radius itself. Inactive sites are included; the access code skips
  them.
- candidates (`get_access_candidates`): every candidate site in the county, as
  `{id, capacity, location}`, with the `name` and `address` that saved results
  keep

Both take the owner of the campaign, or whoever is looking at the map, and give
the loaded sites and that person's own. The database leaves out everyone else's,
so a stranger's site can't be the nearest one either. Without an owner, they give
the loaded sites only.

Analysis runs one county at a time. The access code compares every area with
every provider, so a whole-state run would be slow.

Every add, update or delete of a vaccination site or candidate site calls
`access.cache.clear()`. Loading the data doesn't reach the cache, which lives in
the server's memory. It doesn't have to: a result is found by the exact areas,
sites and radius it was worked out from, so one for old data isn't used again.

## Loading

- Downloaded source files are kept in each package's `raw_data/` with their
  content exactly as downloaded, renamed after what they hold (for example
  `census_counties.txt`). The package README records each file's original
  name, source URL and download date. Loaders do any matching and filtering.
  One file is the exception: of the community centers' tags, only the 6 that the
  loader reads are kept, since others are email addresses and phone numbers.
- `make load_data` makes each collection the same as its raw files, and writes
  only what differs. It says how much that was: nothing, if no file has
  changed. What's new is written before what's gone is deleted, so the app keeps
  working meanwhile, and a load that broke off is put right by the next one.
  What stays the same keeps its id.
- For both kinds of sites, it only looks at those without an `owner`, so the ones
  people added stay as they are.
- A missing raw file is an error, and changes nothing in its collection. Only
  the areas take whatever files there are, one for each state, so there it's an
  error if none is left.
- While a changed file is loaded, the old and the new version of a site can both
  be there for a moment. A plan's coverage doesn't change by that, since the
  second one reaches nobody new.
- To load the cloud database used by the Vercel deployment, set
  `MONGO_URI` and run `make load_data CLOUD_MONGO=1`. `CLOUD_MONGO` must be
  on the command line, because `common.mk` overrides it from the environment.

## Validation

Loaders:

- The Census loaders (states, counties, areas) stop at the first row they
  can't read, such as a population that isn't a whole number or coordinates
  out of range, and raise an error naming it. States, counties and areas use
  their GEOID as `_id`, and two with the same one are refused.
- The vaccination site loader skips rows it can't use and prints how many it
  skipped and why: Rite Aid rows (the chain closed all its stores in 2025),
  repeats of the same pharmacy at the same location (different pharmacies can
  share one), invalid locations or ones over 100 km from the listed county's
  center of population, and out-of-state sites over 10 km from every New York
  area.
- The candidate site loader skips buildings without a name. A site's county
  is the one its source names, unless none of that county's areas is within
  100 km of the site (a wrong label); then, and when the source names no
  county, it is the county of the nearest tract. Long counties like Suffolk
  put real sites over 100 km from the county's center of population, so
  candidate sites are measured against the county's areas instead.

API writes: `add_site` and `update_site` raise `ValueError` with the reason,
so the API should answer 400. An update is checked as the whole site after
the change. The rules:

- Required fields are present, and no unknown ones (such as `id`).
- `name`, `address`, `state_fips` and `county_fips` are text of at most 200
  characters, and `name` isn't blank. `address` can be, since some sources don't
  give one.
- The location is a valid GeoJSON point, with coordinates in range and no
  other fields.
- `capacity` is a whole number of at least 0, `active` is true or false, and
  `site_type` is one of the five types.
- `availability`, if a candidate site has it, names at least one day and none
  twice, and its start is before its end.
- `county_fips` is a county in the site's `state_fips`.
- A vaccination site is within 100 km of its county's center of population; a
  candidate site is within 100 km of an area in its county. This catches
  swapped lat/lon and placeholder coordinates like 0, 0.
- MongoDB can store it: `db_connect`'s `create` and `update` raise `ValueError`
  for a whole number above 2^63 - 1 or a null byte in a field name.

Before any of that, the API answers 400 to a body that couldn't be read back:
one with `NaN` or `Infinity`, a field name that starts with `$`, or more than 10
levels. A body over 1 MB gets a 413.

## Testing

- Database tests use the separate `seDB_test` database (`TEST_DB` in
  `db_connect`). Fixtures drop what they load.
- Expected values come from the raw files, the Census files, MongoDB or
  plain-Python distances, never from copied numbers.
- `geo` distances are checked against MongoDB's own. `read_within` and
  `read_nearest` are checked against plain-Python distances on a small
  hand-built set of points, and the site lookups on the loaded data. Cases
  include inactive sites, filters that match nothing, unknown ids, invalid
  writes, and counties with no areas or sites.
- Every package runs in `make all_tests` (flake8 on each package's modules,
  and pytest).
