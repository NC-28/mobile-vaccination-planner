# Checks

How to know that the road km are complete and right. Each state's file has to pass these before the state is turned
on, and again at each refresh.

## For each state

| | Check | Passes if |
| --- | --- | --- |
| R1 | **The areas** | Each row names an area of the state's tract file. The areas without any row are listed, and R9 looks at them |
| R2 | **Never less than the line** | Each row's road km is at least the straight line from the area's point to the site's |
| R3 | **What's kept** | At most one pharmacy row for each area. Each candidate row is nearer than its area's pharmacy row, within 25 km, and a candidate site of the area's county |
| R4 | **The sites exist** | Each row's point is that of a loaded pharmacy or candidate site, as the loaders read them |
| R5 | **The nearest is the nearest** | For three areas of each county, picked at random with a fixed seed, the engine asked again with every pharmacy within 25 km in a straight line, not in batches, finds the same nearest, to the meter |
| R6 | **Like roads** | The middle of road km divided by the straight line, over the pharmacy rows over 1 km, is from 1.1 to 1.6 |
| R7 | **Far from roads** | Each area or site that's more than 1 km from its nearest road is listed. The ten farthest are looked at on a map |
| R8 | **Much longer than the line** | Each area whose road km to its nearest pharmacy is more than three times the line is listed. The ten biggest are looked at on a map: water, a mountain, or a road that's missing? |
| R9 | **No pharmacy within 25 km** | Each such area is looked at: is it really that remote? |
| R10 | **Sorted and whole** | Sorted by area, kind and road km. No point twice for one area. Every road km to the meter |

R1 to R4 and R10 are part of `data/state_checks.py`, which `make check_data` runs. R5 needs the engine, so the build
step checks it as it goes. R6 to R9 are listed by the build step for a person to read.

If a state fails one, it stays off, as with the checks of the data plan.

## For New York

New York's numbers are known in a straight line, so they show what roads change.

| Check | Passes if |
| --- | --- |
| No county gains access | Each county's share within 5 km by road is at most its share in a straight line. Road km is never less |
| Broome | Its share within 5 km by road, before and after the sample campaign, is written down with the reason for the change |
| The biggest changes | The five counties whose share drops most are explained: which areas, and why the roads are longer there |
| A plan works | The sample campaign is optimized, with its scenario and route, and picks sites if anyone lacks access |
| The pages | The map of Broome at 390 and 1440 px says "by road", and its numbers are those of the API |

Measured while planning, on 2026-12-21, with a script of its own on three counties:

| County | Within 5 km, straight line | By road | Within 10 km, straight line | By road | Areas without a pharmacy within 25 km by road |
| --- | --- | --- | --- | --- | --- |
| Broome | 77.35% | 75.76% | 89.80% | 82.54% | 1 of 57 |
| Kings | 100% | 100% | 100% | 100% | 0 of 805 |
| Hamilton | 0% | 0% | 0% | 0% | 3 of 4 |

The straight-line shares are the app's own, which shows that the script asked the same question. No road km came out
shorter than its line, and every area and site had a route.

## For routes and sites that people add

| Check | Passes if |
| --- | --- |
| By road | A plan in Broome, with the key: every unit by road, and each leg at least as long as its straight line, or with a reason |
| Without Google | The same plan without the key: every unit in a straight line, with the reason, and nothing else fails |
| A site by its address | A candidate site of a person's own in Broome, added with only the address of a loaded one: Google finds it within 0.5 km of the loaded site's point. Its road km are kept for the areas that the rule of [own_sites.md](own_sites.md#measuring-it-by-road) names, worked out again from the database, each at least its straight line |
| Google and the build | For the areas that have both, Google's road km to that site next to the build's to the loaded one, with the reason for each that's more than 1.5 times the other |
| A site without Google | The same without the key: the address is refused with the reason, a point set by hand works, and the site counts in a straight line and says so |
| The day's limit | Stand-ins answering 429 give straight lines and the map, with the reason, in tests. The real limit isn't spent on purpose |
| Requests | The run sends at most 40 to the Routes API and 20 to the Geocoding API, counted |

## What nobody has checked

- Whether OpenStreetMap's roads are complete in every county. The checks R7 and R8 show where they might not be.
- Whether a ferry runs every day.
- Road km in other states than New York and Connecticut.
