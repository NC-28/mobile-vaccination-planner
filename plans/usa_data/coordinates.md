# Coordinates

Only the pharmacies need this. Every other source already has coordinates.

The registry has addresses but no coordinates, so each address is looked up with free
tools, in a fixed order. The tools and their limits are in
[sources.md](sources.md#coordinates).

## The order

Each tool only gets what the ones before it didn't find.

| | Tool | Found, of 57,088 | Together |
| --- | --- | --- | --- |
| 1 | Census Geocoder | 51,413 | 90.1% |
| 2 | Medicare's supplier list | 3,724 | 96.6% |
| 3 | OpenStreetMap's search | About 6 in 10 of the other 1,951 | about 98.6% |
| 4 | By hand, for the ones that matter | | |
| | Still without coordinates: left out and listed | about 800 | |

Step 3 wasn't run for the whole country. It found 57 of the 97 tried in New York and
four rural states.

### 1. Census Geocoder

- Send the addresses in files of 5,000: ID, street, city, state, ZIP code. All of them
  took 13 minutes.
- Use the version of the streets called `Public_AR_Current`, and the geography called
  `Census2020_Current`. The second one matters: it returns the county and area codes of
  the 2020 Census, which the app uses. The newest geography would give Connecticut's
  planning regions instead.
- Take an answer that says `Match`, exact or not. Refuse `No_Match` and `Tie`.
- Refuse an answer in another state than the address. That happened 4 times.

It works out where a house number should be along its street, so it's usually some
meters off, not on the building. Addresses on highways and numbered roads are found
less often: they're 27% of the ones it misses, and 12% of the ones it finds.

### 2. Medicare's supplier list

Look for the same address. The tests only compared the house number and the ZIP code.
Compare the street name too, since two different places can share those.

Found while building: the build compares the first word of the street, without stops,
as the build package says. That word can be a direction that two streets share: one
pharmacy at 9675 NW 117th Ave got the point of 9675 NW 41st St, 6.4 km off, and is
corrected by hand. Where one house number, ZIP code and first word have two places over
1 km apart in the supplier list, neither is taken.

### 3. OpenStreetMap's search

At most one search a second, with a name for the script in each request. Keep every
answer, so that nothing is asked twice. Only take an answer for a building, a house
number or the street, in the same ZIP code or town, not one for the town itself.

### 4. By hand

For the ones that are left, only where it matters: the pharmacy is the only one in its
county, or no other is within 10 km of its town. Write what was found into the
[corrections list](storage.md#corrections).

## When two tools disagree

34,923 pharmacies have a position from both the Census and the supplier list. They're
typically 60 m apart, but not always:

| Apart | How many |
| --- | --- |
| Over 1 km | 1,906 (5.5%) |
| Over 5 km | 390 (1.1%) |

To see which tool is right, these were compared with pharmacies that people have
mapped on OpenStreetMap, in 20 states. Where a mapped pharmacy is at just one of the
two positions, it was the Census's 190 times and the supplier list's 101 times. So the
Census goes first, but a third of the time it's the wrong one.

The rule:

1. Up to 1 km apart: take the Census.
2. Over 1 km: look for a pharmacy mapped on OpenStreetMap. If there's one within 200 m
   of just one of the two, take that one.
3. If that doesn't decide it, take the Census and mark the pharmacy as unsure. In the
   test, that was so for 3 in 4.
4. Unsure and over 5 km apart: check by hand.

Don't use OpenStreetMap's *search* to decide. In the US it
[falls back on the Census's own street data](https://nominatim.org/release-docs/develop/customize/Tiger),
so it agrees with the Census even when both are wrong. Use the mapped
pharmacies (`amenity=pharmacy`).

Found while building, on 2026-12-19: where the supplier list's point lands in
another town that has a mapped pharmacy, the rule takes it, in a city or not.
26 pharmacies took a position over 5 km from the Census's. In 18 of them, the
Census had matched another street or town, and the supplier list was right in
every one that was looked at. In the other 8, the Census had matched the
address exactly, in its ZIP code. It was right 5 times, in the Bronx, Floral
Park, Clinton (Indiana), Ogden (Iowa) and Livingston (New Jersey), which are
corrected by hand, and wrong 3 times, in John Day (Oregon) and Moorpark
(California). A mapped pharmacy with the same name would decide better, but
the mapped pharmacies are kept without names.

## What a wrong position does

In a city, nothing: the next pharmacy is around the corner. In a rural county, a lot.
An area counts as one point, so a pharmacy that's 2 km off can put a whole area of 4,000
people inside or outside the 5 km. In New York, that moves some small counties by 10
points.

So the unsure ones in rural counties are worth the time, and the ones in cities
aren't. Sort them by how many people gain or lose access if the other position is
right, and start at the top.

## The county

| Located by | County |
| --- | --- |
| Census Geocoder | From its answer |
| Anything else | The county of the nearest area, as for candidate sites |

Then check that the pharmacy is within 100 km of an area in that county.

Found while building: near a state line, the nearest area's center can be
across it. So where the nearest area's county is in another state than the
address, the Census Geocoder is asked which county the point is in. That
happened 10 times, and every time the point was in the address's state.

## What gets kept

Every result goes into the pharmacy file in the repo, with how it was found, so a
refresh only looks up what's new. [storage.md](storage.md#the-pharmacy-file) has the
columns.

The Census uses another system for its coordinates (NAD83) than the map (WGS84). They
differ by about a meter, so they're used as they are.

## If a tool stops working

| Tool | Then |
| --- | --- |
| Census Geocoder | Geocodio, 2,500 addresses a day for free. All of them would take 23 days, a refresh one or two |
| Medicare's supplier list | Leave the step out. OpenStreetMap's search then gets about 5,700 addresses, which takes under two hours |
| OpenStreetMap's search | Geocodio: the 1,951 fit into one day |
