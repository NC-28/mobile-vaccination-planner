# How a road distance is measured

What "within 5 km by road" means, what the build keeps for each area, and why that's enough for every answer the app
gives.

## Road km

For an area and a site, road km is the sum of three parts:

1. the straight line from the area's point to the nearest road that a car may use
2. the shortest drive along roads, to the road nearest the site
3. the straight line from that road to the site's point

The area's point is its center of population, as today. The trip goes from the area to the site, the way people
travel, so one-way streets count in that direction.

If the sum comes out shorter than the straight line, the straight line counts. That can happen on a straight road,
since the engine uses its own Earth radius, 0.08% smaller than MongoDB's. So road km is never less than the
straight-line km that the app uses today. A site that's out of reach in a straight line is out of reach by road too.

### Which roads

The roads of OSRM's own car profile, which comes with the engine, with three of its settings changed:

| Setting | In the car profile | Here | Why |
| --- | --- | --- | --- |
| `weight_name` | `routability`: the fastest drive | `distance`: the shortest | The radius is a distance. The profile's own comment names this value for the shortest distance |
| `excludable` | toll roads, motorways, ferries | none | The engine would prepare the network once more for each, for nothing. Preparing Rhode Island with `contract` took 65 seconds instead of 18 |
| `restricted_access_tag_list` | private, delivery, destination, customers, permit, residents, unknown | destination, unknown | With the shortest distance, the profile no longer holds back from private roads, so a drive could cut through a gated estate. Roads marked "destination" are public, and stay |

So these count: motorways down to residential streets, service roads, ferries, one-way streets, turn rules, gates and
barriers. These don't: footpaths, cycleways, steps, private roads, and roads under construction.

The build step makes this profile from the engine's own, and stops if one of the three settings isn't there exactly
once. A newer engine with another profile then can't change the distances unnoticed.

Before anything else, the build step keeps only what the profile can drive on: the ways whose `highway` value has a
speed in the profile's table, the ferries, and the turn rules, with every node they use and its tags. In New York's
region, the footways, paths, tracks and cycleways that it leaves out hold 28% of the road points.

## What's kept, and why that's enough

For a radius r, the app answers two questions:

1. **Does an area have access?** Yes, if an active vaccination site is within r.
2. **Which areas without access would a candidate site reach?** Those within r of it.

The first only needs the nearest pharmacy by road: an area has access at r exactly when that pharmacy is within r.

The second only matters while the area has no access, so while r is less than the nearest pharmacy's road km. A
candidate site reaches the area when its own road km is at most r. So it has to be nearer than the nearest pharmacy.
One that's farther can never reach the area while the area lacks access, at any radius.

So the build keeps, for each area:

- **the nearest pharmacy by road,** if one is within 25 km
- **each candidate site of the area's county that's nearer by road than that pharmacy,** and within 25 km

Candidate sites of other counties aren't needed, since a campaign only uses those of its own county. A pharmacy can be
in any county or state.

### An example

An area's nearest pharmacy is 3.1 km away in a straight line, but across a river, and 7.2 km by road. A school is
4.0 km away by road, and a library 9.5 km.

| Radius | Access | The school reaches it | The library reaches it |
| --- | --- | --- | --- |
| 5 km | No: 7.2 is more than 5 | Yes: 4.0 | No |
| 8 km | Yes | It doesn't matter | It doesn't matter |

The library never matters: by the time a radius reaches 9.5, the pharmacy at 7.2 already gives access. So the build
keeps the pharmacy and the school, and not the library. In a straight line, this area has access at 5 km today.

### Sites that people add

A vaccination site or a candidate site that someone adds with an account comes after the build, and the engine never
runs on Vercel. So the API measures it with Google's Routes API when it's saved, from the areas that it could reach
before their nearest pharmacy: those whose straight line to it is shorter than that pharmacy's road km, and than
25 km. By the reasoning above, no other area's answer can change because of it. For an area that wasn't measured, the
site counts by its straight line ([own_sites.md](own_sites.md#measuring-it-by-road)).

What's kept stays enough. A vaccination site of a person's own can only make an area's nearest site nearer. That
leaves fewer candidate sites that matter, never more.

## The largest radius

Road km is worked out up to 25 km. So:

- a campaign's radius, and the map's, is at most 25 km. Today it can be anything up to 20,037 km.
- an area without a pharmacy within 25 km by road has no access at any radius
- the details of such an area say that the nearest vaccination site is more than 25 km away by road

25 km is about the 15 miles that Medicare's drug plans have to meet for rural pharmacy access. Each km more makes
every county's roads bigger, and the build slower.

## One county at a time

Preparing roads for the engine needs memory: about 180 MB, plus 530 bytes for each point of a road. That was
measured in Rhode Island and Connecticut. WSL has 7.7 GB here. The Northeast's roads have 56 million points, and New
York's with 25 km around it 35 million, so either would need well over 10 GB.

So the build prepares one county at a time. Its roads are those in a box: the box around the county's areas, made
25 km wider on each side. A trip of 25 km never leaves the circle of 25 km around its start, so the box has every road
of every trip that counts, across county and state lines. Every pharmacy within 25 km of the county's areas is in it.

For each state, the build cuts out the state's own box once: the box around all its areas, 25 km wider. Then, for
each county, it:

1. cuts the county's box out of the state's, with the roads that cross its edge in full
2. prepares it for the engine: `extract` with the profile, then `partition` and `customize`
3. asks the engine for the road km of each area, as below
4. keeps the county's rows, and deletes the prepared files

The engine can prepare a network two ways. `contract` took 224 seconds for Brooklyn's box, and `partition` with
`customize` 13. Their road km were the same: 1,232 of 1,250 to 0.1 m, and none more than 0.3 m apart. So the build
uses the second, which the engine calls MLD.

Measured on 2026-12-21, with every kind of road still in, so a little slower than the build will be:

| County | Areas | Cut | Prepare | Ask | Most memory |
| --- | --- | --- | --- | --- | --- |
| Hamilton, in the Adirondacks | 4 | 80 s | 0.9 s | 0.2 s | 2.2 GB, in the cut |
| Broome | 57 | 87 s | 6.6 s | 3.6 s | 2.7 GB, in the cut |
| Kings, Brooklyn, the densest | 805 | 100 s | 54 s | 66 s, prepared with `contract` | 2.9 GB, in the cut |

The cut takes the longest, since it reads the state's whole box each time. New York's 62 counties should take about
two hours, after the state's box, which took 6 minutes and 3.6 GB.

### Asking the engine

For each area of the county:

1. **The nearest pharmacy.** Take the pharmacies in the order of their straight-line distance, 25 at a time, and ask
   for the road km to each. Stop when the next one's straight line is longer than the nearest road km found, since
   road km is never less than the straight line, or when it's longer than 25 km.
2. **The candidate sites.** Take the county's candidate sites whose straight line is shorter than that road km, and
   at most 25 km, and ask for their road km. Keep those that are shorter than the pharmacy's road km, and at most
   25 km.

The engine answers a table: from one point to many, with each point's distance to its nearest road. A site with no
route from the area, such as one on an island without a ferry, isn't kept.

The batches are a shortcut, so the build checks them as it goes: for three areas of each county, picked at random
with a fixed seed, it asks again with every pharmacy within 25 km at once, and stops if the nearest differs.

## What it can't tell

- Each area is still one point. A big rural area spreads over many km, and its people live at different distances.
- Traffic, a closed bridge, or a ferry that doesn't run every day.
- Whether people have a car, and how long the trip takes without one.
- Roads that OpenStreetMap doesn't have make a trip look longer. A road that it has wrong can make one look shorter.
