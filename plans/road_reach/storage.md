# Files, database and refreshes

Where the road distances are kept, from the build to the database, and how they stay up to date.

```mermaid
flowchart LR
    G["Geofabrik<br/>region's roads"] --> B["roads/build.py<br/>on this computer"]
    R["The repo's areas,<br/>pharmacies and candidate sites"] --> B
    B --> Q{"Checks"}
    Q -->|pass| F["roads/built_data/<br/>road_km_ny.csv"]
    F --> L["make load_data"]
    S["States that are on"] --> L
    L --> D[("MongoDB<br/>road_km")]
```

## A new package: `roads`

It has the shape of the other place packages ([wiki](../../wiki/packages/places.md)), like `vaccination_sites`, whose
file is built too:

| File | What |
| --- | --- |
| `roads/build.py` | The build step: `python -m roads.build --cache <folder> --region <Geofabrik's file> <state codes>`, or a county's code to try one county. It needs the engine's own Python, and never runs on Vercel or in `make load_data` |
| `roads/requirements.txt` | The two packages that only the build step needs, with their versions. The API's `requirements.txt` stays as it is, so Vercel installs nothing new |
| `roads/built_data/road_km_<code>.csv` | The road km of one state, made by the build step |
| `roads/load.py` | `read_road_km()` reads the files of the states that are on, and `load_road_km()` writes them into the database |
| `roads/query.py` | The collection's name and fields, and the road km of a county's areas |
| `roads/tests/`, `roads/makefile`, `roads/README.md` | As in the other packages. The README says where the roads came from, which day, and how the file is built |

## The file

One file for each state that has road km, such as `roads/built_data/road_km_ny.csv`. One row for each distance that's
kept ([method.md](method.md#whats-kept-and-why-thats-enough)), sorted by area, kind and road km, so that git shows
what a refresh changed.

| Column | What |
| --- | --- |
| `geoid` | The area: its Census tract code |
| `kind` | `pharmacy` for its nearest pharmacy by road, `candidate` for a candidate site of its county that's nearer |
| `longitude`, `latitude` | The site's point, exactly as the site's loader reads it |
| `km` | Road km, to the meter, rounded up, so that it's still at least the straight line |

An area has at most one `pharmacy` row, and none if no pharmacy is within 25 km by road. An area without any row has
nothing within 25 km. Sites at one point make one row, since their road km is the same.

New York's file will have about 15,000 rows and stay under 1 MB. That's estimated from Broome, Kings and Hamilton,
which had 3.5, 1.9 and 3.8 rows for each area.

### Why the point, not an ID

A site gets its ID in the database when it's loaded, after the build. The road km from an area to a site depends
only on their two points, so the point names the site. Two sites at one point, such as a school and a library in one
building, have the same road km, which is right.

The app compares the points as numbers. They come from the same files, read by the same functions, so they're equal
to the last digit.

## The database

A new collection, `road_km`, with one record for each area of the states that are on:

| Field | What |
| --- | --- |
| `_id` | The area's tract code |
| `county_fips` | Its county, with an index, since every request asks for one county |
| `pharmacy` | `{location, km}` of its nearest pharmacy by road, or no such field |
| `candidates` | `[{location, km}, ...]`: the candidate sites that are nearer, or an empty list |

`location` is a GeoJSON point, as everywhere else in the database.

For New York, 5,411 records of about 2 MB with the index. The free plan's 512 MB has room, with 85.5 MB used today.

## Loading

`make load_data` loads `road_km` first, with `load_docs()`, which writes only what differs. Its records are made from
files alone, so the order doesn't matter to the database.

A state that's on must have its file. Without one, loading stops with the state's name, and since the road km come
first, nothing else has changed yet. So a state is turned on with its road km, or not at all.

**Load into a local database first, always.** The `.env` file points to the live database.

## The build's cache

The build step keeps what it made in its cache folder, outside the repo:

| What | Size, New York |
| --- | --- |
| The region's file, from Geofabrik | 1.8 GB |
| Only the roads that cars may use, the ferries and the turn rules | under 536 MB, which every kind of road took |
| The state's box | under 329 MB, the same way |
| One county's box, prepared for the engine | about 400 MB for Kings, the biggest, deleted after the county |
| Each county's rows, once done | small |

A build that breaks off goes on with the next county that has no rows yet.

## Routes

Nothing of a route is saved, as today: it's worked out each time it's asked for, and its legs by road come from
Google then ([routes.md](routes.md)). Google's terms don't allow keeping its answers anyway.

## Sites that people add

A site of a person's own keeps its road km in its own record, in `vaccination_sites` or `candidate_sites`, as
`road_km`: a list of `{area, km}`, with the area's tract code. A site that Google couldn't measure, or that was added
before, has no such field. About three areas for each site, so a few hundred bytes. The point that Google found is the
site's `location`, as a point set on the map is today ([own_sites.md](own_sites.md)).

They're measured when the site is saved with a new point, never by a refresh. After a refresh, an area whose nearest
pharmacy moved farther counts the site by its straight line until the site is saved again.

## Refreshes

| What changes | Then |
| --- | --- |
| The pharmacies, every 3 months | Build the road km of the states that are on again. A new or closed pharmacy changes who is nearest |
| The candidate sites, once a year | The same |
| The roads | They change slowly. Take Geofabrik's newest file at each of the refreshes above |
| A state is turned on | Build its road km first |
| A site that someone adds | Nothing: Google measures it when it's saved |

For each one: build, run the checks, look at what changed in git, commit, load locally, then load the live database.
Nothing of this runs by itself.

## Going back

The files in git are the truth. To undo a bad refresh, take back the commit and run `make load_data` again. Saved
plans keep working either way, since they store their sites' names, addresses and points.
