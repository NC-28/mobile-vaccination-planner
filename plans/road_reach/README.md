# Road distances for reach: plan

Today the app measures every distance as a straight line. A river, a lake or a mountain in between doesn't count, so
some areas look as if they had a pharmacy nearby when the drive is much longer. This plan measures reach by road: who
has a vaccination site within the radius, and whom a clinic would reach. A unit's route is measured by road too,
with Google's Routes API. A site that someone adds is found by its address and measured by road when it's saved, with
Google as well.

**Status:** planned on 2026-12-21, after the whole country's data was merged. Not built yet. The package for a `/goal`
run that builds it is [build_package/](build_package/README.md).

## Goal

An area has access when a vaccination site is within the campaign's radius by road. A candidate site reaches an area
when the drive from the area to it is within the radius. Everything else works as today: each area is one point, the
optimizer picks the sites that reach the most people, and routes are planned as now. A route then gives each leg's
km and drive time by road, from Google, or a straight line when Google can't answer.

It's done when:

1. every area of New York has its road km, made from OpenStreetMap's roads with the open routing engine OSRM
2. the map, the reports of access, the optimizer and the scenarios use them
3. a unit's route gives its legs by road, from Google's Routes API with the demo key, and straight lines when it
   can't answer
4. a site that someone adds is found by its address with Google's Geocoding API, and measured by road with its Routes
   API when it's saved, with the map and straight lines when Google can't answer
5. the pages say "by road", and the [checks](checks.md) pass

## In numbers

| | Today, in a straight line | By road, measured while planning |
| --- | --- | --- |
| Broome's people within 5 km of a vaccination site | 77.35% | 75.76% |
| Broome's people within 10 km | 89.80% | 82.54% |
| Brooklyn's people within 5 km | 100% | 100% |
| The largest radius | 20,037 km | 25 km |
| A unit's km between stops | In a straight line | By road, from Google: 7% to 61% longer for 12 places in Broome |
| A site that someone adds | Set on a map, measured in a straight line | Found by its address, and measured by road from 3 areas in the middle: one request to each of Google's two APIs |
| Building New York's road km on this computer | | About two hours |
| New York's file in the repo | | About 15,000 rows, under 1 MB |
| The database, of 512 MB that are free | 85.5 MB | About 2 MB more |
| Cost | $0 | $0 |

Roads were 1.35 times the straight line in Broome, in the middle, and 1.39 times in Brooklyn. One area in Brooklyn
is 6.9 times farther by road than in a straight line, across water.

## The design in short

1. **Worked out ahead of time, on this computer.** A build step reads OpenStreetMap's roads and asks the engine for
   the distances. It never runs on Vercel, and the app never needs the engine: it reads road km from the database,
   like everything else.
2. **Road km** is the shortest drive on roads open to cars, from the area's point to the site's, plus the straight
   walk from each point to its road. It's never less than the straight line ([method.md](method.md#road-km)).
3. **Only what can change an answer is kept:** for each area, its nearest pharmacy by road, and the candidate sites of
   its county that are nearer than that pharmacy ([method.md](method.md#whats-kept-and-why-thats-enough)).
4. **Up to 25 km.** That's the largest radius a campaign or the map can have.
5. **One county at a time,** with its roads and 25 km around them, since a whole state's roads need more memory than
   this computer's WSL has.
6. **Sites that people add** come after the build, so the API finds them by their address and measures them by road
   when they're saved, with Google's Geocoding and Routes APIs and the same key. When Google can't answer, the map and
   straight lines stand in ([own_sites.md](own_sites.md)).
7. **New York is built and loaded.** Connecticut is the pilot: built and checked, but off, like the other states'
   data.
8. **Routes are measured by road when they're shown,** with Google's Routes API and the demo key: one request for
   each unit, 100 a day. When Google can't answer, they're straight lines, as today, and say so
   ([routes.md](routes.md)).

```mermaid
flowchart LR
    O["OpenStreetMap's roads<br/>from Geofabrik"] --> B
    P["Areas, pharmacies<br/>and candidate sites"] --> B["Build step, with OSRM<br/>one county at a time"]
    B --> K{"Checks"} --> F["roads/built_data/<br/>in the repo"]
    F --> L["make load_data"] --> D[("MongoDB")]
    D --> A["The app: access,<br/>the optimizer, the map"]
```

## The documents

| Read | To find out |
| --- | --- |
| [method.md](method.md) | What road km is, what's kept for each area, and why that's enough |
| [sources.md](sources.md) | Where the roads come from, the engine, and what could replace them |
| [storage.md](storage.md) | The new package, its file, the database, loading and refreshes |
| [backend_changes.md](backend_changes.md) | What changes in the API, and what stays |
| [routes.md](routes.md) | A unit's route by road: Google's Routes API, the demo key's 100 a day, and the straight lines when it can't answer |
| [own_sites.md](own_sites.md) | Sites that people add: found by their address, and measured by road when they're saved, with Google |
| [frontend_changes.md](frontend_changes.md) | What people see change |
| [checks.md](checks.md) | How to know that the road km are right |
| [rollout.md](rollout.md) | The phases, the risks, and what's left for later |
| [build_package/](build_package/README.md) | The package for a `/goal` run that builds phases 1 to 8 of the rollout |

## Decisions

Proposed on 2026-12-21. The build follows them, unless the owner changes one before starting it.

| Question | Answer | Why |
| --- | --- | --- |
| Distance or time? | Road km, the shortest drive | The radius stays a distance in km, as people know it. Time would need a speed for every road, and assumes a car |
| Which roads? | Those open to cars, with one-way streets, turn rules and ferries. Not private roads, footpaths or cycleways | A clinic is reached by car or bus. A path through a park would make some trips look shorter than they are |
| From where to where? | From the area's center of population to the site's point, plus the walk to the road at each end | Each area is one point today, and stays one |
| The largest radius? | 25 km | About the 15 miles that Medicare's drug plans must meet for rural pharmacy access. Each km more makes the build slower |
| Sites that people add? | Found by their address with Google's Geocoding API, and measured by road with its Routes API when they're saved, from the areas that they could reach. Their point and road km are kept with them. The map and straight lines when Google can't answer | The owner's request of 2026-12-21. They come after the build, and the engine can't run on Vercel. Asking at every view would use up the 100 a day. Google's terms don't allow keeping its answers for good ([own_sites.md](own_sites.md#keeping-what-google-answers)) |
| Routes? | Their legs by road, from Google's Routes API with the demo key, in the order of today. Straight lines when Google can't answer | The owner's choice for a personal project that few people use: 100 requests a day are enough, cost nothing, and nothing breaks when they're used up |
| Which states? | New York, and Connecticut as the pilot | Only New York is on. The others get their road km when they're turned on |
| Which engine, for reach? | OSRM, run on this computer | Free and open, and its answers may be kept. Google's may not, and the build needs hundreds of thousands ([sources.md](sources.md#what-else-was-looked-at)) |
| How often? | With each refresh of the pharmacies, every 3 months | A new or closed pharmacy changes who is nearest. Roads change slowly |
| The access report of an area? | It lists the nearest pharmacy by road, not every one in range | Only the nearest is kept, and no page uses the list |
| The circle around a picked place on the map? | It goes | A circle is a straight line. The details say the road km |
| The sample campaign and the example? | Optimized again by road, in the build, and in the live database after the merge | The home page would show numbers that the map doesn't |
