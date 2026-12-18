# States, counties and areas

Areas are the base of everything: the app measures access for each one, and a
campaign plans for the areas of one county. This is the simplest part of the plan,
since the method doesn't change. Only the number of files does.

Source: the Census files in [sources.md](sources.md#areas-counties-and-states).

## What gets loaded

| | Today | Whole country |
| --- | --- | --- |
| States and DC | 51, and Puerto Rico | The same, already loaded |
| Counties | 3,143, and 78 in Puerto Rico | The same, already loaded |
| Areas | 5,411 in New York | 84,414 |
| People in those areas | 20,201,249 | 331,449,281 |

An area is a census tract, and its location is where its residents live on average,
not the middle of the map. Each area's record stays as it is now. See
[geospatial_design.md](../../docs/data/geospatial_design.md#collections).

Every state's numbers are in [states.md](states.md).

## Rules

1. **One file for each state,** named `census_tracts_<code>.txt` like New York's, and
   kept exactly as downloaded.
2. **All 51 files go into the repo at once,** also those of states that aren't on yet.
   The other steps need them: to find the county of a site, and to check its location.
   Puerto Rico's comes with the rest of Puerto Rico.
3. **A short list says which states are on,** for example a file next to the area files with
   one state code on each line. Only the areas of those states go into the database.
   Today, adding a state's file is what turns it on. That no longer works once all files
   are there.

The list is what controls the rollout. The app offers a county as soon as its areas
are in the database, and not before. So pharmacies and candidate sites can be loaded
for the whole country at once, without any of it showing up early.

Turning a state off again deletes its areas. Campaigns in its counties can then no
longer be planned, so only do that while nobody has any there.

## Checks

| Check | Result on 2026-12-17 |
| --- | --- |
| Each state has as many areas as the Census counts for it | 84,414 in all, as in the [official totals](https://www.census.gov/geographies/reference-files/2020/geo/tallies.html) |
| The people in a county's areas add up to the county's population | Exactly, for all 3,221 counties |
| No two areas have the same ID | The loader already refuses that |

## Special cases

**Areas where nobody lives.** 566 of the 84,414, such as airports, parks and open
water. New York has 53 of them today. They change no result, since they add nobody.
Keep them, so that the totals match the Census.

**Very wide counties.** In 38 counties, some areas are over 100 km from the county's
center of population. The app refuses a site that's over 100 km from that center, so
it would refuse real places there. [backend_changes.md](backend_changes.md) has the
fix. The counties are listed in [states.md](states.md#very-wide-counties).

**Connecticut.** In 2022, the Census began to use the state's 9 planning regions instead
of its 8 counties. The 2020 files and the app use the counties (`09001` to `09015`). The
newer school, college and library files use the regions (`09110` to `09190`). The two don't
line up, so a code can't be translated. Take the county of these sites from their
location instead. No other state has this problem.

**Counties with the same name.** 1,743 of the 3,143 counties share their name with one
in another state: there are 31 called Washington. 37 of New York's 62 do too. So a
county always has to be shown with its state, and matched by its code, never by
its name.

Six names even appear twice in one state, since a city there is a county of its own:
Baltimore (MD), St. Louis (MO), and Fairfax, Franklin, Richmond and Roanoke (VA). The
city's code ends in 510 or more. Show those as "Baltimore city", for example.

**Washington, DC** is one county with 206 areas. It has no town halls in the USGS
data.

**Puerto Rico** isn't part of the first version, though its areas are in the Census
files. The Census tool only found 34% of its pharmacies, since addresses there often need
an extra part, the urbanization. And its libraries didn't answer the survey. It can
follow later.

**Guam, American Samoa, the Northern Marianas and the US Virgin Islands** can't be
covered: the Census doesn't publish centers of population for their areas.

## Why the 2020 Census

It's the latest full count. Newer yearly figures are estimates from a sample, and
less certain for an area as small as these. The weakness is that places which have
grown fast since 2020 count with too few people. The next full count is in 2030.
