# Sources and tools

Where the roads come from, which tools work out the distances, and what could replace them. Everything here is free,
and nothing runs on Vercel.

| What | Source | Version when planned | License |
| --- | --- | --- | --- |
| Roads | OpenStreetMap, as Geofabrik's extract of the US Northeast: New York, New Jersey, Pennsylvania and New England | `us-northeast-latest.osm.pbf`, 1.8 GB, made on 2026-12-20. Geofabrik makes a new one every day | Open Database License. The app already credits "© OpenStreetMap contributors" |
| The routing engine | OSRM, the Python package `osrm-bindings` | 26.10.0, from 2026-10-01 | BSD, 2 clauses |
| A unit's route, and a site that someone adds, by road | Google's Routes API, `computeRoutes`, with the demo key in `.env` | Asked each time a route is shown, and when a site is saved with a new point. 100 requests a day | Google Maps Platform's terms. A route's answer isn't kept. A site's road km are, with the site ([own_sites.md](own_sites.md#keeping-what-google-answers)) |
| A site's point, from its address | Google's Geocoding API, v4, with the same key | Asked when a site is saved with a new address. 100 requests a day, apart from the routes' | Google Maps Platform's terms. The point is kept with the site |
| Reading the roads | pyosmium, the Python package `osmium` | 4.4.0, from 2026-12-10 | BSD, 2 clauses |
| Areas, pharmacies, candidate sites | The repo's own files, read with the loaders' own functions | As in the repo | As today |

## The roads

[Geofabrik](https://download.geofabrik.de/north-america.html) cuts OpenStreetMap into regions, and updates them
every day. The build needs the roads of a state and of 25 km around it ([method.md](method.md#one-county-at-a-time)),
so it takes the smallest region that holds both:

| States | Region | Size, 2026-12-20 |
| --- | --- | --- |
| New York, Connecticut | `north-america/us-northeast` | 1.8 GB |
| Another state, later | Its own region: `us-midwest`, `us-south`, `us-west` or `us-pacific`. Where its 25 km cross into another region, the whole country, `north-america/us`, 11.8 GB | |

Canada and Mexico aren't in these regions, so a drive through them doesn't count. Near New York's northern border,
that only matters on the few roads that cross it.

The download's address and its date go into `roads/README.md`, as the other packages' READMEs do for their sources.
The file itself stays out of the repo: it's 1.8 GB, and only the distances made from it are kept.

## The engine

[OSRM](https://project-osrm.org) is an open routing engine, one of those that openstreetmap.org offers for directions.
Its Python package, `osrm-bindings`, has everything the build needs, without admin rights: the engine's own tools
(`osrm-extract`, `osrm-contract`), its car profile, and distance tables called from Python, with each point's distance
to its road. Its wheel for Linux is 21 MB and needs Python 3.12 or newer. With pyosmium, it installed in 4 seconds.

Tried on this computer on 2026-12-21, in a throwaway Python of its own in WSL:

| Step | Rhode Island | Connecticut |
| --- | --- | --- |
| The region's file | 51 MB | 208 MB |
| Its roads only, with pyosmium | 11 s, 10 MB | 38 s, 41 MB |
| Points of roads | 0.74 million | 3.37 million |
| Preparing: extract | 9 s, 0.58 GB of memory | 55 s, 1.97 GB |
| Preparing: contract | 18 s, 0.19 GB | 56 s, 0.82 GB |
| On disk, prepared | 154 MB | 633 MB |

The Northeast, the same day:

| Step | Time | Memory | Result |
| --- | --- | --- | --- |
| Download, 1.8 GB | 13 minutes | | |
| Its roads only | 451 s | 2.3 GB | 536 MB: 7.2 million ways, 56 million points |
| New York's box, with 25 km around it | 352 s | 3.6 GB | 329 MB: 4.5 million ways, 35 million points |
| One county's box, prepared and asked | 1.5 to 3.7 minutes | 2.9 GB at most | [method.md](method.md#one-county-at-a-time) |

The build keeps only the roads that cars may use, so it will be a little quicker than this.

## Reading the roads

pyosmium reads and writes OpenStreetMap's files. The build uses it to keep only the roads, the ferries and the turn
rules of the region, and to cut the boxes of the state and of each county out of them. Its wheel is 2 MB.

## What else was looked at

| Tool | Why not |
| --- | --- |
| Google's Routes API, for reach | Its answers may not be kept, and Google's terms forbid making new data from them. It's free for only 10,000 routes a month, and reach needs hundreds of thousands. For a unit's route, which is asked for when it's shown, and for a site that someone adds, it's what the plan uses |
| Google's Route Matrix, and its first Geocoding API | Both refuse the demo key: they need billing. Tried on 2026-12-21. The Routes API's `computeRoutes` and the Geocoding API v4 answer it |
| Valhalla | Free and open too, with a Python package. Not tried, since OSRM installed and worked on the first try |
| GraphHopper | Needs Java, which isn't installed |
| openrouteservice | A service on the web, with a limit each day. New York alone needs over ten thousand tables |
| A graph of our own in Python | It would mean writing the car profile's rules again: one-way streets, turn rules, gates, ferries |
| A factor on the straight line, such as 1.3 | It can't see the river. That's the reason for this plan |

## Downloads

| What | When | Size |
| --- | --- | --- |
| Geofabrik's Northeast | Once in the run, again at each refresh | 1.8 GB |
| `osrm-bindings` and `osmium`, from PyPI | Once in the run, into the engine's own Python | 23 MB |
| The project's own packages, from `requirements-dev.txt`, which brings `requirements.txt`, into the same Python | Once in the run | 131 MB installed, with the two above. It took 9 seconds while planning, with pip's cache |

Geofabrik asks people not to download the same file again and again. The build keeps it in its cache until the run
ends.

To look at a place for the checks R7 to R9 of [checks.md](checks.md), the run opens openstreetmap.org's map in Chrome,
at most 60 times.
