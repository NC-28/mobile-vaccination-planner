# Architecture

How Reach works, and why it works that way. The
[README](README.md) says what the app does, how to run it and how to use its API.

The app answers four questions in order:

**Where is access poor? → Where should clinics go? → Who goes where, and when? → What changes if the limits change?**

It measures geographic access to vaccination. It doesn't try to predict who medically needs a vaccine.

## Technology

| Part | Technology |
| --- | --- |
| API | Python with Flask and Flask-RESTX, which also makes the Swagger docs |
| Database | MongoDB, with 2dsphere indexes for nearest and radius queries |
| Frontend | React, built with Vite. Leaflet draws the map |
| Tests and lint | pytest and flake8, run with make. Vitest and oxlint for the frontend |
| CI and hosting | GitHub Actions runs every test on each push. Vercel puts every push to `master` live, once the tests have passed |

## How it fits together

```mermaid
flowchart LR
    UI["React frontend<br/>frontend/"] -->|HTTP / JSON| API["Flask-RESTX API<br/>server/"]
    API --> SEC["Accounts and permissions<br/>security/"]
    API --> CAMP["Campaigns and mobile units<br/>campaigns/, mobile_units/"]
    API --> PLAN["Plans and routes<br/>deployments/"]
    API --> OPT["Access and optimizer<br/>access/"]
    API --> GEO["Places<br/>states/, counties/, areas/,<br/>vaccination_sites/, candidate_sites/"]
    PLAN --> OPT
    PLAN --> RT["Routing<br/>routing/"]
    PLAN --> CAMP
    PLAN --> GEO
    SEC --> DB["data/db_connect.py"]
    CAMP --> DB
    PLAN --> DB
    GEO --> DB
    DB --> M[("MongoDB")]
```

Requests come into the endpoints in `server/`, which call the matching package. Only `data/db_connect.py` talks to MongoDB. The optimizer and the routing take plain Python data and return results without touching the database, so they can be tested on their own.

## Packages

| Package | What it does |
| --- | --- |
| `server/` | The API: `endpoints.py` creates the app, and each group of routes is a RESTX namespace in its own `*_endpoints.py` file |
| `security/` | Accounts, logins, the check that a person is signing up, and who can do what |
| `campaigns/`, `mobile_units/` | Checks and storage. `campaigns/` also has the lifecycle, and the description that the campaign form is built from |
| `deployments/` | Reads a campaign's data, runs the optimizer on it or on a what-if scenario, saves the results and works out their routes |
| `access/` | Who has access, whom each candidate site would reach, which sites to choose and how many doses each gets |
| `routing/` | Which mobile unit takes which site, in what order, and on which day |
| `states/`, `counties/`, `areas/`, `vaccination_sites/`, `candidate_sites/` | One kind of place each: `load.py`, `query.py`, and `raw_data/` with the source files. `vaccination_sites/` has `built_data/` and the build step `build.py` instead, and `candidate_sites/` has both |
| `geo/` | Coordinates and distances |
| `data/` | `db_connect.py`, the checks that the packages share, `state_checks.py` for the data of every state, and `corrections.csv`, the pharmacy positions corrected by hand |
| `examples/` | Helpers to describe a form |
| `frontend/` | The React app |

Every Python package has a `tests/` folder, and a makefile that includes `common.mk`.

## Data model

Locations are GeoJSON points, longitude first. Places are a hierarchy: **state → county → area**, where an area is a census tract. Every site records its state and county, and a campaign plans for one county.

| Collection | What's in it |
| --- | --- |
| `states` | code, name, FIPS, location |
| `counties` | name, FIPS, state, population, location |
| `areas` | name, GEOID, state, county, population, target_population, location. The location is the center of population: where the residents live, not the middle of the map |
| `vaccination_sites` | name, address, state, county, location, capacity, active, owner |
| `candidate_sites` | name, address, site_type, state, county, location, capacity, availability (the days and hours it can host a clinic), owner |
| `mobile_units` | name, dose_capacity, active, operating_window (the days and hours it works), base_location (where its routes start), owner |
| `campaigns` | name, county_fips, available_doses, unit_ids (the mobile units that go), first_day, last_day, radius_km, objective, status, deployment_id (its current results), owner |
| `deployments` | campaign_id, selected_sites (with the name, address, location and doses of each), metrics, the settings they came from, is_scenario. Their routes aren't saved: see [Routes and scenarios](#routes-and-scenarios) |
| `accounts` | username, password_hash, wrong_passwords, locked_until. A password is only stored as a hash |
| `secrets` | The key that the API signs logins with. It makes the key itself |

[docs/data/geospatial_design.md](docs/data/geospatial_design.md) has the rules for places: their sources, checks, loading and queries.

## Permissions

Anyone can look around without an account. With one, a person works in a private workspace: they can do anything with what they add, and can't see or change anyone else's. What `make load_data` loads has no owner. Everyone sees it, and nobody can change it in the app. There is no admin.

| Item | Create | Read | Update | Delete |
| --- | --- | --- | --- | --- |
| `vaccination_sites`, loaded | | Everyone | Nobody | Nobody |
| `vaccination_sites`, added by a person | With an account | Its owner | Its owner | Its owner |
| `candidate_sites`, loaded | | Everyone | Nobody | Nobody |
| `candidate_sites`, added by a person | With an account | Its owner | Its owner | Its owner |
| `mobile_units` | With an account | Its owner | Its owner | Its owner |
| `campaigns`, with their results, scenarios and routes | With an account | Its owner | Its owner | Its owner |

What a person adds has their username as its `owner`, which the server takes from their login. Their own sites count only on their own map and in their own plans, and their campaigns send out only their own mobile units. An account can have 100 sites of each kind, 20 mobile units and 20 campaigns, so nobody can fill the database. The rules are in `security/security.py`, and the tests compare it with this table. [security/security.md](security/security.md) says why they're in the code.

## From access to a plan

1. **Baseline access.** An area has access if an active vaccination site is within the campaign's service radius of its center of population. An area without one is underserved.
2. **Coverage matrix.** For each candidate site, work out which underserved areas are within the radius.
3. **Choosing sites.** Pick the candidate site that reaches the most people who aren't reached yet, mark its areas as reached, and score the rest again. Scoring again after each pick is what stops overlapping sites from counting the same people twice.
4. **Limits.** Stop when there are enough sites or nobody new can be reached. Each mobile unit visits one site on every day it works, so there are at most as many sites as the units' working days between the campaign's first and last day, added up. The doses are the campaign's, or what its units carry together if that's less. Each site gets doses for the people it newly reaches, up to its capacity and the doses left.
5. **Results.** Save the chosen sites with their doses, and the share of people with access before and after.

Picking one site at a time is simple to explain and to test. It isn't always the best possible choice, but it always reaches at least 63% of the people that the best choice of as many sites would: that's the known limit of this method. [docs/access_algorithm.md](docs/access_algorithm.md) has an example and the assumptions, and [docs/access_contract.md](docs/access_contract.md) the exact inputs and outputs.

## Routes and scenarios

- **Who takes which site.** The chosen sites are split among the campaign's mobile units by the doses each has left. A unit only takes a site if it has a day for it, and its other sites keep theirs. One that was deleted or can't be sent out since stays home. Between equals, the nearest goes.
- **Order.** Each unit goes to the nearest of its sites next, starting from its base.
- **Schedule.** One site a day, on the days the unit works, between the campaign's first and last day. A site that's closed that day waits for the next one it isn't.

A route isn't saved with the results. Each request works it out with the units and the sites' opening hours as they are then, so a unit that breaks down shows at once. Distances are in a straight line, which is enough to say who goes where, but isn't a driving plan. [docs/routing.md](docs/routing.md) has the rules and their limits.

**A scenario** reruns the plan with other doses, units, days or radius, or without some of the sites. It's saved next to the campaign, which stays as it is, so they can be compared.

## Frontend

- **One file for each page.** The build writes an HTML file for each public page, such as `map.html` for `/map`, with its title, its description for search engines and shared links, and the page's heading and lead. So a shared link shows its own words, and the first paint has text before the script runs. The private pages share `app.html`, and every other address gets `404.html` with the status 404. `frontend/vercel.json` sends the private addresses to `app.html` and sets the security headers.
- **The grid.** Every county has squares of the same size for everyone who looks at it, from 1 to 50 km and at most 8 a side, worked out from its areas and places in `src/grid.js`. A square like C4 finds an area or a stop on the map, in the lists and on a printed route sheet.
- **The example.** The home page and the page Example plan show the sample campaign of `data/bkup/demo.json`, with the areas of Broome County and the route as the API gave them, saved in `src/example/`. They need neither the API nor an account, and don't change when the data does.
- **What's loaded when.** The first script has what most visits need. The map with Leaflet, the text pages, the example, the route sheets and the account page come in files of their own. A page's file loads its own early, and asks the API for the campaign form while the script loads.

## Campaign lifecycle

Campaign status is a state table, in `campaigns/lifecycle.py`:

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Optimized: optimize
    Optimized --> Optimized: re-optimize
    Optimized --> Approved: approve
    Optimized --> Draft: reopen
    Approved --> Deployed: deploy
    Approved --> Draft: reopen
    Deployed --> Archived: archive
    Draft --> Archived: archive
```

Editing the settings of an Optimized or Approved campaign sends it back to Draft, since the old results no longer apply. A Draft has no results: reopening a campaign clears them too. Renaming one keeps its status and results. Results a campaign no longer uses are deleted, and of its scenarios only the newest 20 are kept. Deleting a campaign deletes them all. Deployed and Archived campaigns can't be edited. An edit or action is saved only if the campaign is still exactly as that request read it, so a change someone else makes at the same moment isn't overwritten. Each campaign also has a `version`, worked out from its contents. A page sends back the one it showed, so a change to a campaign that someone else has changed since is refused instead of overwriting theirs. Without one, only the first check applies. The campaign form is described by the API, and the frontend builds it from that description.

## Caching

Every scenario with the same radius uses the same coverage matrix, so it's kept in memory. The cache is emptied when someone adds, changes or deletes a site, and when it's full. Vercel can run several copies of the API at once, each with its own cache, and emptying one doesn't empty the others. So a saved matrix is found by everything it depends on: the exact sites, areas and radius.

## API

The README has the [list of endpoints](README.md#api), and the API's own start page has the Swagger docs, with every field and answer. What holds for all of them:

- **Permissions.** Every route for an item that people add says what it needs with `needs()`, which refuses a request without a login before it reads anything else. `check_item()` then answers the same for someone else's item as for one that doesn't exist, so nothing gives away that it's there.
- **Logins.** A login is a signed token that works for 7 days, so the server stores no sessions.
- **Checks.** Each package's `query.py` checks what it stores, and raises `ValueError` with the reason. The endpoint turns that into a 400 with the same words.
- **Two changes at once.** A campaign is saved only if it's still as it was read. A site that changed meanwhile is checked again with both changes, since two valid ones can make an invalid site.
- **Docs.** Tests go through every route the app has, and fail for one that isn't documented or that doesn't say who may use it.

Anyone can sign up, so the API also limits what one account or one script can do: the size of a request and of any text, how much an account can store, and how often a wrong password can be tried. On the live site, a firewall rule limits how many requests one address can send.

## Data

All data is downloaded and kept in the repo, for the 50 states and DC. A file is kept as downloaded in a package's `raw_data/`. Where a download is too big, lists people too, or comes from a web service page by page, a build step makes a smaller file of it in `built_data/`. `make load_data` makes the database the same as those files, and writes only what differs. It loads the areas of the states in `areas/states_on.txt` only, which is New York. `make check_data` checks the data of every state.

| Data | Source |
| --- | --- |
| Counties and areas | US Census Bureau, [Centers of Population for the 2020 Census](https://www.census.gov/geographies/reference-files/2020/geo/2020-centers-population.html). States also use its FIPS codes |
| Vaccination sites | The retail pharmacies in the networks of Medicare's drug plans, with their names and addresses from the federal provider registry (NPPES), placed by the Census Geocoder, Medicare's supplier list, OpenStreetMap and some corrections by hand |
| Candidate sites | Public schools and colleges from the National Center for Education Statistics, libraries from the Institute of Museum and Library Services, town halls from the USGS National Map, and community centers from OpenStreetMap |

Planning doesn't need any outside service. The app uses two: OpenStreetMap draws the streets behind the map's dots, and the map works without them. Cloudflare Turnstile checks that a person is signing up, and only new accounts have to wait if it can't be reached.

## Testing and deployment

- Expected values in the tests come from the source files, from MongoDB or from a second way to work them out, not from copied numbers. The access calculations, the optimizer and the routing also have small hand-made examples: overlapping sites, limits, empty inputs and ties.
- Database tests use their own database, so they never touch real data.
- The frontend's tests use real answers of the API, saved in `frontend/src/testdata/`, and never call one.
- The tests read the Permissions table and the lifecycle diagram from this file, so the code and these two can't drift apart.
- The API and the frontend are two projects on Vercel. The database's connection string and the Turnstile secret are environment variables there, not in the code.

## Decisions

| Question | Answer | Why |
| --- | --- | --- |
| Which county to show the app with? | Broome (`36007`) | It has a city and a rural area with a real gap, and many candidate sites that reach it. In New York City, everyone has a pharmacy within 5 km already |
| How small are the areas? | Census tracts | Small enough to show gaps, and the Census gives each one's center of population |
| Default service radius? | 5 km | Each campaign can use another |
| Whom does a campaign aim to reach? | Everyone who lives there | Planning for certain ages needs other Census data |
| What does a plan optimize? | The most people with access | It's the only objective for now |
| How many doses does a site get? | Up to 250 | What FEMA expects a mobile clinic to give in a day |
| Which pharmacies count? | The retail pharmacies of every state, from national sources | The same sources for the whole country, and a pharmacy across a state line counts for the people on this side |
| Which states are on? | New York | The others' data is built and checked, and waits for a frontend that can pick a state |

## Limits

- Distances are straight lines. A river or a mountain in between doesn't count.
- The population is from the 2020 Census, and each area is one point.
- Pharmacies stand in for all existing vaccination sites.
- Only New York is on. The other states' data is in the repo and checked, with the results in [states.md](plans/usa_data/states.md#checked-on-2026-12-21). A state is turned on in `areas/states_on.txt`, once the frontend can pick one.
- Each campaign is planned by itself: two can send out the same unit on the same day.
