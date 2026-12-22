# Phase 6: Routes by road

A unit's route gives its km and drive times by road, from Google's Routes API with the key in `.env`, and falls back
to straight lines when Google can't answer. The order of stops stays as it is.

**Read first:** [routes.md](../../routes.md), all of it, the wiki's page of [routing](../../../../wiki/packages/routing.md)
and of [deployments](../../../../wiki/packages/deployments.md), and `deployments/route.py`.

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

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C6.1 | Tests | S1 |
| C6.2 | By road (once) | `google_py.sh tmp/tools/pilot.py 36007`: every unit `by_road`, and each leg at least as long as its straight line, or the report says why one isn't |
| C6.3 | Without Google (once) | `py.sh tmp/tools/pilot.py 36007`, without the key: every unit in a straight line, `by_road` false, with the reason that there's no key |
| C6.4 | The site | S2 |
| C6.5 | The pages (once) | S7: Results and the route sheets at 390 and 1440 px say "by road", with drive times |
| C6.6 | Requests to Google (once) | The run's requests so far, counted in `open_items.md`: at most 40 |
| C6.7 | Independent review (once) | S4 |
| C6.8 | Clean | S6, with no Google key in what the phase added |

## Rounds

At least 2.

- **Round 1: It works.** T6.1 to T6.7. Checks C6.1 to C6.6.
- **Round 2: It holds (independent).** S4, and break it on purpose, with the stand-in: an answer with one leg too few,
  a `duration` without its "s", a key that's set but empty. Checks C6.1, C6.4, C6.6 to C6.8.

## Commits

`Measure a unit's route by road with Google's Routes API`, `Say on the pages when a route is by road`.
