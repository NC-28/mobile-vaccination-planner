# Rollout

The order to build this in. Each phase ends with something that can be checked.

Phases 1 to 5 were built from 2026-12-19 to 2026-12-21, on the branch `worktree-usa-data`, and every state
was checked ([the results](states.md#checked-on-2026-12-21)). They were merged on 2026-12-21, and the live database
was loaded the same day, with only New York on (phase 6). Left: the owner optimizes the sample campaign once;
turning the other states on (phase 7), once the frontend can pick a state; the refresh every three months
(phase 8); and Puerto Rico, which waits by [decision 5](README.md#decisions). The boxes below that are open say
what isn't done yet.

Don't load the live database before phase 6. Until then, the live site only changes on
the page "Data and limits", which names the new sources once phases 1 to 5 are merged. So
load the live database right after that merge.

## Phases

### Phase 1: Areas for every state

Add the 51 missing area files and the list of states that are on, with only New York on
it.

- [x] The [decisions](README.md#decisions) are made (2026-12-17)
- [x] All 51 files are in the repo, with their source and date in the README
- [x] Only the areas of the states on the list get loaded
- [x] Check 1 passes for every state

**Done when** the database is exactly the same as before, with New York on the list.

### Phase 2: Pharmacies for the whole country

The biggest phase: the new build step and the pharmacy file
([pharmacies.md](pharmacies.md), [coordinates.md](coordinates.md),
[storage.md](storage.md#the-pharmacy-file)).

- [x] Build the list: the drug plans, the registry, the rules for kinds
- [x] Look up the coordinates with all three tools, and keep every answer
- [x] Settle the disagreements, and check by hand the ones that matter
- [x] The loader reads the new file instead of New York's list
- [x] The distance rule also goes by the county's areas, not only by its center
- [x] Checks 2 to 7, and the ones for the whole country and for New York

New York still has 8 pharmacies unsure (check 6), so this phase isn't done for New York yet.

**Done when** the pharmacies pass for New York and the two pilot states, and every New
York county that changes by more than 5 points is explained.

### Phase 3: Candidate sites for the whole country

Five sources, one at a time ([candidate_sites.md](candidate_sites.md)). Any order works.
Town halls are the easiest, since the source stays the same.

- [x] Town halls
- [x] Libraries
- [x] Public schools, without the online ones and the ones in detention centers
- [x] Colleges, with the branch rule
- [ ] Community centers, state by state. Built for 42: Overpass failed for 9 states, and its answers
      for DC and Minnesota came from an old copy. Ask it again for those 11.
- [x] Checks 8 to 10

**Done when** each kind's numbers fit [states.md](states.md).

### Phase 4: The rest of the backend

The other changes in [backend_changes.md](backend_changes.md).

- [x] The three indexes on the county
- [x] Mobile units can start anywhere in the country
- [ ] County names come with their state. This waits for the frontend that picks a state
- [ ] The API's own description. This waits too
- [x] The tests run on a few states, and the checks are a command of their own
- [ ] The data files aren't deployed with the API. This waits for the owner, since it
      changes what Vercel deploys. They fit meanwhile: about 50 MB of the 500 allowed

**Done when** all tests pass and take about as long as today.

### Phase 5: Pilot

Turn on Connecticut and West Virginia in a local database.

| State | Why this one |
| --- | --- |
| Connecticut | It has an official list to compare with, and the planning regions that can go wrong |
| West Virginia | Its addresses are the hardest to find: if it works there, it works anywhere |

- [x] Both pass every check, some by their reason (Connecticut's check 4, West Virginia's check 8), which
      the owner should confirm
- [x] A campaign in each one, from start to finish: create, optimize, a scenario, the route
- [x] Time a plan for Los Angeles, Chicago, Houston and Phoenix. On Vercel, this waits
      until those states are on in the live database
- [x] Write down what had to be fixed by hand, and how long that took: [the pilot](states.md#the-pilot). It says
      what the other 48 will need

**Done when** you'd trust a plan for either state as much as one for Broome.

### Phase 6: Live, with New York on the new data

- [x] Load the live database, still with only New York on. Done on 2026-12-21, right after the merge
- [ ] Check the live site: Broome, the sample campaign, the map. Broome (77.35%, 34 pharmacies) and the map
      were checked on 2026-12-21. The sample campaign waits for the owner to optimize it once, since its sites
      got new IDs
- [x] Update the README's numbers if any changed. None did

**Done when** the live site works as before. From here on, the results of some New York
counties are different.

### Phase 7: The other states

Turn them on in groups, from the ones that need the least work by hand. The groups are in
[states.md](states.md#order-of-the-states).

| Group | States | What to expect |
| --- | --- | --- |
| A | 24 | Every check that was done passed. Left: check 13, and check 11's look by hand where a county has no placed pharmacy |
| B | 7 | 1 to 4 pharmacies still unsure, most of them looked up by hand once already |
| C | 8 | Community centers missing: ask Overpass for them again |
| D | 9 | More than one check, or many pharmacies unsure. Plan time for the work by hand |

California is in group B. Los Angeles was timed in the pilot: a plan with 100 sites took 1.1 seconds at 5 km, and
2.3 at 1 km.

Other states can be ready and loaded, but stay off on the live site until the frontend can
show them: see below.

### Phase 8: Keep it up to date

- [ ] The first refresh of the pharmacies, three months later, following
      [storage.md](storage.md#refreshes)
- [x] The [docs](backend_changes.md#docs-to-bring-up-to-date-afterwards) describe the whole
      country

## What could go wrong

| Risk | What to do |
| --- | --- |
| Medicare stops publishing the drug plan file, or changes it | The last file in the repo keeps working. Its supplier list is the replacement, with about 70% as many pharmacies |
| The Census Geocoder is down or refuses | Wait, or use Geocodio. Addresses that are known already aren't needed again |
| A state's data is bad | It stays off. The others don't depend on it |
| Wrong positions in rural counties | Check the ones by hand that change the most. The README already says that distances are straight lines, and that an area counts as one point |
| The free database gets too small or too slow | There's room for 5 times the data. After that, MongoDB's smallest paid plan |
| The tests get slow | Phase 4 |

Each phase can be taken back by itself, since the files are in git.

## Later: the frontend

Not part of this plan. What it will need before another state can go live:

| What | Why |
| --- | --- |
| A way to pick the state first | The county list gets 3,143 entries |
| `STATE = 'NY'` in `frontend/src/api/client.js` goes | It asks for New York's counties only |
| A start page that isn't always Broome | It's fixed in `App.jsx` |
| The map with up to 2,498 areas | Brooklyn, the biggest today, has 805 |
| Texts that say New York | The pages and the README |

The backend already answers everything these need: `GET /states`,
`GET /states/<code>/counties`, and the campaign form's list of counties that have areas.

## Not in this plan

- Plans for a whole state or the whole country at once. Each campaign stays in one county.
- Road distances instead of straight lines.
- Vaccination sites other than pharmacies.
- Puerto Rico and the other territories.
- Refreshes that run by themselves.
