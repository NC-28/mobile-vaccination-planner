# Rollout

The order to build this in. Each phase ends with something that can be checked. The
[build package](build_package/README.md) does phases 1 to 8 in one run. Phase 9 is the owner's, after the run.

## Phases

### Phase 1: The engine and the build step

- [ ] The engine's own Python, with `roads/requirements.txt`
- [ ] The profile: OSRM's car profile with its three settings changed ([method.md](method.md#which-roads))
- [ ] The region's roads, and a county's box cut out of them
- [ ] The road km of a county's areas, with the rules of [method.md](method.md#asking-the-engine)
- [ ] The file, and a build that stops and goes on by county
- [ ] Its tests, with a stand-in for the engine, and one with the real engine

**Done when** the build step makes the file of a small county, and the tests pass.

### Phase 2: New York's road km

- [ ] All 62 counties, into `roads/built_data/road_km_ny.csv`
- [ ] Checks R1 to R10, with R1 to R4 and R10 in `data/state_checks.py`

**Done when** the file passes the checks, and what R6 to R9 list was looked at.

### Phase 3: Loading

- [ ] `roads/load.py` and the collection `road_km`, in `make load_data`
- [ ] A state that's on has to have its file

**Done when** loading twice writes nothing the second time, and the database has one record for each of New York's
areas.

### Phase 4: Access by road

The changes in [backend_changes.md](backend_changes.md).

- [ ] The access code reads road km, and own sites stay straight lines until phase 6
- [ ] The cache key has the road km
- [ ] The radius is at most 25 km, in the API and the form
- [ ] The access report and the nearest site of an area
- [ ] The tests, with expected values from road km

**Done when** every test passes, and Broome's numbers by road are those of the check in [checks.md](checks.md#for-new-york).

### Phase 5: What people see

The changes in [frontend_changes.md](frontend_changes.md).

- [ ] The words, the circle, the radius box
- [ ] The saved answers, the sample and the example, again by road

**Done when** the frontend's tests, lint and build pass, and the pages look right at 390 and 1440 px.

### Phase 6: Routes and own sites, with Google

The changes in [routes.md](routes.md) and [own_sites.md](own_sites.md).

- [ ] A unit's legs by road from Google's Routes API, in the order of today, and straight lines when it can't answer
- [ ] The route's answer says which, and why
- [ ] The pages say "by road" with the drive times, and the privacy page names Google
- [ ] The example's route by road
- [ ] A site that someone adds, found by its address with Google's Geocoding API, and set on the map when it can't
- [ ] Its road km from Google's Routes API when it's saved, kept with it and used by access, and straight lines when
      Google can't answer
- [ ] The Sites form by address, its messages, and the list

**Done when** a plan in Broome shows its route by road with the key, and in straight lines without it, and a site
added in Broome by its address is found there and reaches areas by road.

### Phase 7: Pilot in Connecticut

Connecticut borders New York, has a coast with ferries to Long Island, and its road km aren't known yet.

- [ ] Its road km, built and checked, in `roads/built_data/road_km_ct.csv`
- [ ] Turned on in the run's own database only, with a campaign from start to finish
- [ ] What it took, for the other states

**Done when** you'd trust a plan in Connecticut by road as much as one in Broome.

### Phase 8: Docs

- [ ] The docs of [backend_changes.md](backend_changes.md#docs-to-bring-up-to-date-afterwards), the README's pictures
      of the sample, and the wiki

### Phase 9: Live

The owner's, after the merge.

- [ ] Look for saved campaigns with a radius over 25 km. They can't be optimized until it's changed
- [ ] Load the live database from the run's worktree, before the merge, still with only New York on. Today's API
      doesn't read the new collection, so nothing changes on the site until the merge
- [ ] Put the Google key into the API's settings on Vercel, `GOOGLE_MAPS_API_KEY`, for Production. Without it, live
      routes stay straight lines, and sites are set on the map and measured in a straight line
- [ ] Merge, with a merge commit
- [ ] Optimize the sample campaign again, with its scenario of 500 doses
- [ ] Look at the live site: Broome, the map, the details of an area, a route by road, and a site of your own added by
      its address

**Done when** the live site says "by road", and its numbers are those that the build measured.

## What could go wrong

| Risk | What to do |
| --- | --- |
| A county's box needs more memory than WSL has | Split the county's areas in two, each with its own box. Brooklyn's, the densest, needed 2.9 GB while planning, and New York's own box 3.6 GB |
| Geofabrik is down | Wait. Its files are mirrored, and the build keeps the one it has |
| A new engine gives other distances | The versions are fixed in `roads/requirements.txt`. A new one is a refresh of its own, with the checks again |
| Some counties lose a lot of access | That's what the plan is for. Checks R8 and R9 show the reasons, and the docs say that road km is longer |
| A saved campaign has a radius over 25 km | It's refused with the reason until someone changes it. Phase 9 looks for them first |
| Google cuts the demo key's limit, or ends it | Routes and new sites are straight lines, sites are set on the map, and the pages say so. Another key, or one with billing, goes into the same setting |
| The 100 requests of a day are used up | Routes are straight lines until the next day. For addresses, the map stands in |
| Google finds an address in the wrong place | The save says what it found, and the site can be moved on the map. A place more than 100 km from the county is refused, as today |
| The build takes long | It goes on by county where it stopped |

Each phase can be taken back by itself, since the files are in git.

## Later

- **Other states,** when they're turned on: their road km first, from their Geofabrik region. On this computer, about
  1.5 to 4 minutes for each county, most of it to cut the county's box out of the state's. A state with many counties,
  such as Texas with 254, would take most of a day.
- **The refresh** of the road km with the pharmacies, every three months ([storage.md](storage.md#refreshes)).

## Not in this plan

- Ordering a unit's stops by road, and lines along the roads on the plan's map ([routes.md](routes.md#what-it-leaves-out)).
- A unit's base by its address, and measuring a site again by itself ([own_sites.md](own_sites.md#what-it-leaves-out)).
- Travel time instead of distance for reach.
- Walking, cycling or transit.
- Several points for one area.
