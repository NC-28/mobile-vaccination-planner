# Candidate sites

Candidate sites are the buildings where a mobile clinic could set up. The five kinds
stay the same. What changes is where they come from: New York's schools, colleges and
libraries are from the state's Education Department, and every other state needs a
national source.

The files and their columns are in [sources.md](sources.md#candidate-sites).

## What gets loaded

For the 50 states and DC:

| Kind | In the source | Left out | Loaded | New York today | New York then |
| --- | --- | --- | --- | --- | --- |
| Public schools | 101,119 | 1,912 | 99,207 | 4,391 | 4,831 |
| Colleges | 6,274 | 2,049 | 4,225 | 332 | 305 |
| Libraries | 16,701 | none | 16,701 | 762 | 1,055 |
| Town halls | 20,448 | none | 20,448 | 1,220 | 1,220 |
| Community centers | 14,715 | about 1,100 without a name | about 13,600 | 535 | about the same |
| **Together** | | | **about 154,000** | **7,240** | **about 7,900** |

That was planned on 2026-12-17. On 2026-12-20, OpenStreetMap's answers for 42 states had 13,553 community centers,
about 1 in 5 without a name, so 10,732 were loaded, and 151,463 candidate sites in all.

The source count for libraries already leaves out bookmobiles, books by mail and
closed libraries. Every state's numbers are in [states.md](states.md#areas-and-candidate-sites).

## Rules for every kind

| Field | Rule |
| --- | --- |
| `name` | As the source writes it. A place without a name is left out, as now |
| `address` | Street, city, state and ZIP code in one line, leaving out what the source lacks, as now |
| `site_type` | `school`, `college`, `library`, `town_hall` or `community_center`, as now |
| `location` | The source's own coordinates. They don't need an address lookup |
| `county_fips` | The county that the source names, if the 2020 Census has it. Otherwise the county of the nearest area, as now for sites without one |
| `state_fips` | The county's state. If the source names another state, the place is refused and listed |
| `capacity` | 250 doses, as now |
| `availability` | Not set, as now |

**The county** comes from the source for schools and colleges (`CNTY`), and for
libraries from the first five digits of `CENTRACT`. Town halls and community centers
have none. Connecticut's codes never match the 2020 Census, so all its sites go by the
nearest area.

Going by the nearest area isn't perfect near a county line. Tested on the schools, it
gives the county that the source names for 97.6% of them.

**Several places in one building** all stay. The 99,207 schools are at 90,524 different
spots. It does no harm: once one of them is chosen, the others reach nobody
new, so the optimizer never picks two.

## Public schools

Left out:

| Why | How to tell | How many |
| --- | --- | --- |
| Online only | `VIRTUAL` is `Full Virtual` in the school characteristics. For a school that isn't in them yet, words like "virtual" or "online" in its name | 1,305 |
| In a detention center | Its name has "detention", "juvenile", "correction", "prison", "jail" or "JJAEP" (Texas's program for it) | 607 |

These two counts include Puerto Rico. Special education, alternative and vocational
schools stay: they're real buildings.

The characteristics are from 2024-25, one year older than the list of schools. 1,060
schools are new since then. When the 2025-26 characteristics come out, use those.

**How good it is:** 99% of New York's schools in the app have one from this list
within 300 m. In a random 1,500 schools, 96.9% are within 1 km of where the Census
tool puts their address. 99.8% are in the state that they name.

## Colleges

The source has every school after high school, also beauty schools and truck driving
schools. Keep only:

1. those that give degrees (`DEGGRANT` is 1), are active (`CYACTIVE` is 1), and aren't
   just an office (`SECTOR` isn't 0), according to NCES's directory
2. the branches of those. A branch has an 8-digit ID, and its first six digits are the
   main college's. The directory doesn't have branches, so look up the main college

Left out, in the whole source with Puerto Rico:

| Why | How many |
| --- | --- |
| No degrees, only an office, or closed | 1,922 |
| A branch of one without degrees | 88 |
| New, and in no directory yet | 79 |
| A program in a prison | 10 |

420 branches stay. The prison programs are the ones with "correction" or "prison" in
their name.

**How good it is:** this is the weakest kind. The list has one point for each college
or branch, and not every branch: 84% of New York's colleges in the app have one within
1 km. It matters little, since colleges are under 3% of all candidate sites, and
schools are nearly everywhere. If it has to be better, the USGS colleges layer adds
some: together, the two lists cover 90% of New York's.

## Libraries

Keep main libraries and branches (`C_OUT_TY` is `CE` or `BR`) that aren't closed for
now (`STATSTRU` isn't 23). That leaves out 736 bookmobiles and books-by-mail services,
and 51 closed libraries.

**How good it is:** 97% of New York's libraries in the app are in it, plus about 300
that aren't in the app yet, since the state's list only has some of the branches. Only
2 of 16,859 are in another state than they name. 98.5% are within 1 km of where the
Census tool puts their address.

## Town halls

The same source as now, for every state instead of only New York. Nothing is left out.

80% of them were added before 2022. Town halls rarely move, so that matters less than
for a shop. 97.9% are within 1 km of where the Census tool puts their address.

Hawaii and DC have none: Hawaii has no cities or towns with their own government.

## Community centers

The same source as now, from the Overpass service, one state at a time. It's often
overloaded, so try again, and then on its second server. A state that fails on both goes
without community centers until the next try. Keep only the 6 tags that the loader
reads: the others have email addresses and phone numbers. The state extracts of
Geofabrik aren't used: they're 12.3 GB for the whole country, and reading them needs a
package that the project doesn't install.

Volunteers add these places, so some states have more than others: from 2.1 for
100,000 people in Louisiana to 11.5 in New Mexico. New York has 2.9, so most states
have more than the app shows today.

## Does every county have enough

Yes, with three exceptions. Counting only schools, colleges, libraries and town halls,
these counties have no candidate site at all:

| County | People |
| --- | --- |
| Loving, Texas | 64 |
| Kalawao, Hawaii | 82 |
| Buffalo, South Dakota | 1,948 |

The app already handles a county without any: the plan has no sites. A person can also
add their own.

## What changes for New York

New York gets the same sources as every other state. That means about 700 more
candidate sites, mostly schools and library branches. The loaded sites get new IDs.
Saved plans keep working, since they store the name, address and location of their
sites.

New York's own files would have kept its colleges better. But it would then need its own
loader and its own refresh, so it was [decided](README.md#decisions) against.
