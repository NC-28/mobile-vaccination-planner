# What changes in the backend

Most of the backend doesn't care which state it plans for: it works on one county at a
time. These are the places that assume New York, or that one state is loaded. For each,
this says what has to be true afterwards, not how to write it.

## Has to change

| | Today | Why it breaks | Afterwards |
| --- | --- | --- | --- |
| 1 | `areas/load.py` loads every area file it finds | All 51 files will be there, also of states that aren't ready | It loads the areas of the states that are on |
| 2 | `vaccination_sites/load.py` reads New York's Medicaid list, and keeps pharmacies of other states within 10 km | Only New York has this list | It reads the national file, for all states at once. The 10 km rule goes |
| 3 | `candidate_sites/load.py` reads New York's education files | The same | It reads the five national files, with the rules in [candidate_sites.md](candidate_sites.md) |
| 4 | A pharmacy has to be within 100 km of its county's center (`vaccination_sites/load.py` and `query.py`) | It would refuse 27 real pharmacies in very wide counties, such as 6 in Clark County, Nevada | Within 100 km of its county's center, or of any area of its county. That refuses none |
| 5 | A mobile unit has to start within 100 km of the center of some county (`mobile_units/query.py`) | 134,526 people live farther than that from all of them, for example in the east of Kern County, California. A unit there would be refused | Within 100 km of some county's center, or of any area |
| 6 | Counties are looked up without an index | Each lookup reads the whole country | An index on `county_fips` ([storage.md](storage.md#indexes)) |
| 7 | The campaign form lists counties by name only (`campaigns/form.py`) | 1,743 counties share their name with one in another state, and 6 names are twice in one state | The label has the state's code too, such as "Broome, NY". A city that's a county of its own says so, such as "Baltimore city, MD" |
| 8 | The API's title page says "in New York State" (`server/endpoints.py`) | It isn't true anymore | It names the country |

In numbers 4 and 5, the county's center has to stay in the rule. The database only has
the areas of states that are on. Without the center, people could no longer add a site
just across a state line, which they can today.

In number 5, checking every area for each new unit is 84,414 distances. Looking up the
nearest area in the database is quicker: it already has an index on their location.

Number 7 also makes today's county picker usable for other states, without touching the
frontend. Numbers 7 and 8 only matter once other states are on, so they wait for the
frontend that picks a state.

## Stays as it is

| What | Why it's fine |
| --- | --- |
| The records in the database | No new fields |
| The optimizer, routing, campaigns, accounts | They only see one county |
| The addresses of the API | `/states/<code>/counties` already takes any state |
| Finding pharmacies near a county | It searches by distance, across state lines. 2,595 pharmacies around Los Angeles took 20 ms |
| Distances at the date line | Alaska's farthest islands are past 180 degrees. The distance formula handles that |

## Speed

The app's own optimizer was timed on the country's biggest counties, on a normal
computer, with the national candidate sites and the pharmacies of Medicare's supplier
list:

| County | Areas | Candidate sites | Radius 5 km | Radius 1 km |
| --- | --- | --- | --- | --- |
| Los Angeles, CA | 2,498 | 2,673 | 0.8 s | 10.6 s |
| Cook, IL (Chicago) | 1,332 | 1,792 | 0.2 s | 2.5 s |
| Harris, TX (Houston) | 1,115 | 1,339 | 0.3 s | 2.2 s |
| Maricopa, AZ (Phoenix) | 1,009 | 1,456 | 0.2 s | 1.7 s |
| Kings, NY (Brooklyn) | 805 | 681 | under 0.1 s | 0.4 s |

So nothing has to be made faster to cover the country. A small radius in Los Angeles
is the slowest case. On Vercel it will take longer, but a request may run for 300
seconds.

If it's too slow after all, the fix is to compare each site only with the areas close
to it, instead of with all of them.

The memory for repeated plans (`access/cache.py`) is sized for New York. Its biggest
entry is about 0.3 MB, and it keeps up to 100. Los Angeles has three times Brooklyn's
areas, so measure this one again.

## The API's size on Vercel

The data files grow from 3.5 to about 50 MB. The API never reads them, so leave the
`raw_data` folders out of what's deployed. Even with them it would fit: the limit for a
Python function is 500 MB. Leaving them out changes what Vercel deploys, so that's the
owner's to decide, and the build leaves them in.

## Tests

Today, the tests read the real files of New York and load them many times. With 15 to 20
times the data, that would make every push slow, and a push goes live only once the tests
have passed.

- Run the loaders' tests on a few states that cover the special cases: New York,
  Connecticut (planning regions), Nevada (wide counties), Maryland (a city and a county
  with one name) and DC (one county).
- Keep expected values coming from the source files, not from copied numbers.
- The checks of the whole data are a command of their own, run at each refresh and not
  at each push. See [checks.md](checks.md).

## Docs to bring up to date afterwards

`README.md` (what it covers, data sources), `ARCHITECTURE.md` (data, decisions, limits),
`docs/data/geospatial_design.md` (scope, sources, loading, validation), and the README
of `areas`, `vaccination_sites` and `candidate_sites`.
