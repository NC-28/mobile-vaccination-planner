# Phase 6: Routes and own sites, with Google

A unit's route gives its km and drive times by road, from Google's Routes API with the key in `.env`, and falls back
to straight lines when Google can't answer. The order of stops stays as it is. A site that someone adds is found by its
address with Google's Geocoding API, and measured by road with the Routes API when it's saved, with the map and
straight lines when Google can't answer.

**Read first:** [routes.md](../../routes.md) and [own_sites.md](../../own_sites.md), all of them, the wiki's pages of
[routing](../../../../wiki/packages/routing.md), [deployments](../../../../wiki/packages/deployments.md) and
[places](../../../../wiki/packages/places.md), `deployments/route.py`, `server/site_endpoints.py`,
`vaccination_sites/query.py`, `candidate_sites/query.py`, `frontend/src/pages/SitesPage.jsx` and
`frontend/src/components/Records.jsx`.

## Tasks

- **T6.1 The legs by road.** In `deployments/route.py`, `_route()` keeps the order and the schedule of today, then asks
  Google's Routes API for the legs, as routes.md says: one request for each 25 stops in between, with Python's own
  `urllib`, no new package, and a timeout of 10 seconds. The key comes from `GOOGLE_MAPS_API_KEY` in the environment,
  read where the request is made, so a test can leave it out. Each visit's `distance_km` is then its leg by road, and
  it gets `drive_minutes`. The unit gets `by_road`: true. When Google can't answer, for any reason of routes.md, the
  unit's legs are straight lines, as today, `by_road` is false, and `fallback` says why, in a sentence that the page
  can show.
- **T6.2 The answer.** The route's model in `server/deployment_endpoints.py` has the new fields, and the description of
  `distance_km` says "by road, or in a straight line when `by_road` is false, without the trip home".
- **T6.3 The pages.** In `frontend/src/components/RouteView.jsx`, a unit's line and the timetable say "by road" with
  the drive time, or "in a straight line" with the `fallback` when `by_road` is false or missing, as in a route saved
  before this phase. The same in the sheet's note (`SHEET_NOTE` in `frontend/src/pages/SheetsPage.jsx`) and in
  `DISTANCES_HINT`. Each sentence is written once, in the file that shows it.
- **T6.4 Privacy.** The page "Privacy and terms" says that Google gets the points of a unit's base and stops when a
  route is shown, and `THEIR_RULES` in `frontend/src/pages/PrivacyPage.jsx` gets Google's privacy policy.
- **T6.5 Tests.** With a stand-in for Google that answers what the test gives it, never the real one: the legs by road
  and the sum; no key, where nothing is sent; an answer of 429; another error; no answer in time; fewer legs than
  steps; 30 stops, which take two requests whose legs join in order. Expected km and minutes come from the stand-in's
  answers, worked out in the test. `tests.sh` never has the key: a test that could reach Google without the stand-in
  fails. In the frontend, the words for a route by road and for one in a straight line, from saved answers.
- **T6.6 The example by road.** In the run's database, the sample as T5.5 leaves it, or loaded and optimized again the
  same way: its route through `google_py.sh`, saved as `frontend/src/example/route.json`, so that the home page and
  `/example` show a route by road. `frontend/src/example/example.test.js` still passes. The saved routes of
  `frontend/src/testdata/` stay as they are: they show straight lines, as an answer without `by_road` does.
- **T6.7 The pages, by road.** S7 for Results of the sample and its route sheets, with `api.sh`, which has the key.
- **T6.8 A site by its address.** Number 18 of backend_changes.md, as "Finding the address" in own_sites.md says: the
  address with ", <the county's name> County, <the state's code>" added, Google's Geocoding API v4, the first result
  unless it's `APPROXIMATE`, then today's checks of a site, with their reasons. The request is made as T6.1's is: with
  `urllib`, a timeout of 10 seconds, and the key read where it's made. Both of Google's requests, their addresses and
  the names of their fields stand in one module that routes and sites share. Each refusal has a reason that the page
  can show.
- **T6.9 Its road km.** Numbers 19 and 20, as "Measuring it by road" says: the areas of the rule, nearest first, 13 to
  a request and at most 4 requests, through the same code as T6.1. Each area's leg is read in order, the straight line
  counts where it's longer, and each km is rounded up to the meter. Kept with the site as `road_km`, and left out of
  the API's answers. When Google can't answer, the site is saved without them. A change of the point drops the old
  ones. A save of a site without them measures it again, even with no change.
- **T6.10 Access with them.** Numbers 2 to 5, 9 and 10 of backend_changes.md for own sites: their road km, and the
  straight line for an area that isn't in them. `docs/access_contract.md` says so.
- **T6.11 The form and the list.** "Adding a site" in frontend_changes.md, in `SitesPage.jsx` and the components it
  uses, and the page Parts. The Data page's sentence about sites you add, and the privacy page's about Google, as
  "Words" there says.
- **T6.12 Tests.** As "Tests" in backend_changes.md says for sites that people add, with stand-ins for both of Google's
  APIs, never the real ones. In the frontend: the form with the map folded, the map opened by a refused address, the
  message with the address that Google found, the message when a site is in a straight line, and the row of such a
  site, from answers that the tests give.
- **T6.13 A try.** `tmp/tools/pilot.py` gets the option `--own-site`. Before it optimizes, it takes the county's loaded
  candidate site that the most areas keep in their `candidate_km`, of those whose address starts with a number, and
  adds a candidate site of its own with only that address. It prints the answer's status, the address that Google
  found, how far that is from the loaded site's point, `by_road`, and the areas of its `road_km`, read from the
  database, each with Google's km next to the build's road km of the loaded site for the same area. If the address is
  refused, it prints why, and adds the site at the loaded site's point instead, as a person would on the map. It
  deletes the site at the end with the rest.
- **T6.14 The Sites page.** S7 for the Sites page of Broome, with `api.sh` and an account made as `pilot.py` makes it,
  logged in as T5.6 does it: the form of a new candidate site, and a site added by an address, with its message. Then
  the account and what it added are deleted.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C6.1 | Tests | S1 |
| C6.2 | By road (once) | `google_py.sh tmp/tools/pilot.py 36007`: every unit `by_road`, and each leg at least as long as its straight line, or the report says why one isn't |
| C6.3 | Without Google (once) | `py.sh tmp/tools/pilot.py 36007`, without the key: every unit in a straight line, `by_road` false, with the reason that there's no key |
| C6.4 | The site | S2 |
| C6.5 | The pages (once) | S7: Results and the route sheets at 390 and 1440 px say "by road", with drive times |
| C6.6 | Requests to Google (once) | The run's requests so far, counted in `open_items.md`: at most 40 to the Routes API and 20 to the Geocoding API |
| C6.7 | Independent review (once) | S4 |
| C6.8 | Clean | S6, with no Google key in what the phase added |
| C6.9 | A site by its address (once) | `google_py.sh tmp/tools/pilot.py 36007 --own-site`: Google found the address within 0.5 km of the loaded site's point, `by_road` is true, and the areas of its `road_km` are those that the rule names, worked out again for the check from the database. Each km is at least its straight line, and the plan works. The report has Google's km next to the build's, with a sentence for each that's more than 1.5 times the other |
| C6.10 | A site without Google (once) | `py.sh tmp/tools/pilot.py 36007 --own-site`, without the key: the address is refused with the reason that there's no key, the site at its point is saved without `road_km`, `by_road` is false, and the plan works |
| C6.11 | The Sites page (once) | S7: the form at 390 and 1440 px, with the address after the name and the map folded, and the site added by its address, with the address that Google found |

## Rounds

At least 3.

- **Round 1: Routes by road.** T6.1 to T6.7. Checks C6.1 to C6.6.
- **Round 2: Sites by address and by road.** T6.8 to T6.14. Checks C6.1, C6.4, C6.6, C6.9 to C6.11.
- **Round 3: It holds (independent).** S4, and break it on purpose, with the stand-ins: a route's answer with one leg
  too few, a `duration` without its "s", a key that's set but empty, an address's answer without `location`, a result
  that's only a town, a chain of areas with one leg too few, and a leg shorter than its straight line. Checks C6.1,
  C6.4, C6.6 to C6.8.

## Commits

`Measure a unit's route by road with Google's Routes API`, `Say on the pages when a route is by road`, `Find a site by
its address with Google`, `Measure a site that someone adds by road`, `Add a site by its address on the Sites page`.
