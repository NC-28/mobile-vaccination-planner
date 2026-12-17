# Checks

How to know that the data is complete and correct. Every state has to pass these before
it's turned on, and the whole country again at each refresh.

The limits come from what was measured on 2026-12-17, so a state that fails is really
different from the others.

## For each state

| | Check | Passes if |
| --- | --- | --- |
| 1 | **Areas** add up | The people in each county's areas are exactly the county's population |
| 2 | **Number of pharmacies** | From 10 to 27 for 100,000 people. Measured: from 11.5 (Hawaii) to 25.3 (West Virginia) |
| 3 | **Pharmacies with coordinates** | At least 95% after all tools |
| 4 | **Pharmacies against the official list,** where there is one | At least 95% of its retail pharmacies are in the plan file |
| 5 | **Pharmacies in the right state** | Each one is in the state that its address names |
| 6 | **Positions that two tools disagree on** | Each one that's over 5 km apart is decided or checked by hand |
| 7 | **Closed chains** | No Rite Aid, and no Eckerd of that chain. A few unrelated shops have a similar name |
| 8 | **Candidate sites by kind** | Within 5% of the numbers in [states.md](states.md), for each kind |
| 9 | **Candidate sites by county** | Every county has at least one. Known exceptions: Loving (TX), Kalawao (HI) and Buffalo (SD) |
| 10 | **Distance** | Every place is within 100 km of an area of its county |
| 11 | **Counties without a pharmacy** | Each one is looked at by hand: is there really none? |
| 12 | **A plan works** | For the state's biggest and smallest county: it finishes within 60 seconds, and picks sites if anyone lacks access |
| 13 | **The result makes sense** | See below |

If a state fails one, it stays off, and the others go on without it.

### Does the result make sense

Numbers can all pass and still be wrong together. So for each state, look at:

1. the five counties with the lowest share of people within 5 km of a pharmacy, and the
   five with the highest. The lowest should be remote, the highest cities.
2. the state's share, against [states.md](states.md#pharmacies).
3. the areas next to a state line: do pharmacies on the other side count?
4. three counties on a map, picked at random. Are the pharmacies where the streets are?

## For the whole country

| Check | Passes if | Measured |
| --- | --- | --- |
| Pharmacies in all | Within 5% of the industry's own count | 57,088 against 56,127: 1.7% more |
| People within 5 miles of a pharmacy, in a straight line | From 89% to 94%. A 2022 study found 88.9% by road | 92.1% |
| Areas, and people in them | Exactly 84,414 and 331,449,281 | Both exact |
| Counties without any candidate site | Only the 3 known ones | 3 |
| Size of the database | Under 150 MB | About 85 MB |

## For New York

New York has data that's known to work, so it shows whether the new method changes
anything that it shouldn't.

| Check | Passes if | Measured |
| --- | --- | --- |
| Broome before the sample campaign | 77.35%, as today | 77.35% |
| Broome after it | 93.67%, as today | 93.67%, with today's candidate sites and with the new ones |
| Counties whose share changes by under 1 point | At least 45 of 62 | 46 |
| Counties that change by more than 5 points | Each one is explained | Not done yet |

## At each refresh

Compare the new files with the ones in the repo:

| Check | Stop and look if |
| --- | --- |
| Pharmacies that disappear in a state | More than 5% |
| Pharmacies that are new in a state | More than 5% |
| Places of one kind in a state | More than 10% more or fewer |
| A whole kind, or a whole state, is missing | Always |
| Pharmacies that moved by more than 1 km without a new address | Any |

Then run the checks for each state again. They only take a few minutes, since nothing
has to be looked up.

## What has been checked already

All of this was done once on 2026-12-17, in memory, for the whole country. Nothing of
it is in the repo yet.

| Data | Result |
| --- | --- |
| Areas | All 84,414 are there, and every county adds up exactly |
| Pharmacies | Compared with the official lists of New York, Texas, Connecticut and Delaware. See [pharmacies.md](pharmacies.md#how-good-it-is) |
| Coordinates of pharmacies | Compared between two tools, and with pharmacies mapped in 20 states. See [coordinates.md](coordinates.md#when-two-tools-disagree) |
| Schools, colleges, libraries, town halls | The source's coordinates against the Census's position for the same address, for 1,500 random places of each kind |
| Candidate sites in New York | Against the ones in the app today. See [candidate_sites.md](candidate_sites.md) |
| Database | Size, loading and lookups with records of the whole country |
| Speed | The app's optimizer on the country's four biggest counties, and on Brooklyn |

The coordinates of the candidate sites, in numbers:

| Kind | Typically apart | Within 1 km | Within 5 km |
| --- | --- | --- | --- |
| Schools | 119 m | 96.9% | 99.4% |
| Colleges | 140 m | 97.3% | 99.2% |
| Libraries | 36 m | 98.5% | 99.3% |
| Town halls | 57 m | 97.9% | 99.1% |

## What nobody has checked

- Official lists of the other 46 states and DC. Few seem to publish one for free.
- Whether a pharmacy gives vaccines.
- Whether a building would let a clinic in, or has enough room.
- How long loading and planning take on the cloud database and on Vercel.
- Community centers outside New York, other than how many there are.
