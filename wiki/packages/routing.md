---
sources: routing/, docs/routing.md
checked: 377cb41
---

# Routing

It decides which mobile unit takes which of the sites the optimizer chose, in what order, and on which day. It takes plain Python data and calls no database code. It imports only field names: `LOCATION` from `data/db_connect.py`, `AVAILABILITY` from `candidate_sites/query.py` and the unit fields from `mobile_units/query.py`. Loading units and opening hours, and the endpoint, belong to [deployments](deployments.md). Choosing the sites belongs to [access](access.md).

The rules are in [`docs/routing.md`](../../docs/routing.md): "Rules" (who goes, who takes which site, visit order, schedule), "Assumptions" (a visit is a whole day, no restocking, straight lines, no trip home) and "Known limits". This page does not repeat them.

## Files

- `routing/unit_assignment.py`: `assign_sites(units, sites, days)` returns `(assignments, reasons)`. Assignments are site ids by unit id. Reasons are texts by the id of each site left over. It also holds the reason texts `NO_UNITS`, `CLOSED`, `NO_DAYS` and `TOO_FEW_DOSES`, and `NEGATIVE_DOSES`.
- `routing/route_planner.py`: `order_sites(start, sites)` returns site ids, always the nearest one left, starting from a GeoJSON point. The first listed wins a tie.
- `routing/schedule.py`: the day logic. `working_days()` lists a unit's dates in the campaign. `shared_hours()` is the overlap of a unit's window and a site's hours. `open_days()` filters the days by that overlap. `fits()` says whether sites can each get a different day. `schedule_visits()` places the ordered sites on days. `VISIT_DATE` is the key of a visit's date.
- `routing/makefile`: the test target, from `common.mk`.
- `routing/__init__.py` is empty.

## How it connects

- `plan_route()` in `deployments/route.py` is the only caller of the three steps. It leaves out deleted and inactive units, runs `working_days()` and `assign_sites()`, then `_route()` for each unit. `_route()` runs `order_sites()` and `schedule_visits()` and adds up the distance and doses. The endpoint is `GET /deployments/<id>/route`.
- `plan_route()` works out each unit's days once, and hands the same opening hours both ways: in the sites, as `AVAILABILITY`, to `assign_sites()`, and as `hours` to `_route()`. If the two ever disagree, `schedule_visits()` drops visits without a warning.
- `working_days()` is also called by `_limits()` in `deployments/optimize.py`. It counts the visits all units can make and passes that count as the optimizer's `MAX_SITES`.
- `VISIT_DATE` is imported by `server/deployment_endpoints.py` for the response model.
- Imports: `SITE_ID` and `DOSES` from `access/optimizer.py`, `AVAILABILITY` from `candidate_sites/query.py`, the unit field names from `mobile_units/query.py`, `DAYS`, `START`, `END` and `WEEK` from `data/checks.py`, `distance_km()` from `geo/distance.py`.
- It reads and writes nothing in MongoDB. Nothing about a route is saved.

## Rules it keeps

- Data given to `assign_sites()` is not changed. A test checks this.
- Every site ends up in exactly one place: a unit's list or the reasons.
- A unit's doses never go below zero, and each unit's sites can all have different days.
- The reason is exact: `NO_UNITS` if there are no units, else `CLOSED` if no unit has an open day for the site, else `NO_DAYS` if a unit that works then has enough doses, else `TOO_FEW_DOSES`.
- Equal choices are decided by list order. Units go in the order of the campaign's unit list (`plan_route()` builds it so), and sites in the order given. The same input gives the same output.
- A site with no `AVAILABILITY` key, or `None`, is always open. A negative dose count raises `ValueError`.
- Dates are `date` objects inside, and text (`isoformat()`) in a visit.
- A visit's start and end are the overlap of the unit's window and the site's hours, not the whole window.

## Tests

- `routing/tests/test_schedule.py`: random cases checked against a slow way (every day and hour, or trying every placement). `fits()` is compared with `can_place()`, a brute-force check written in the test. Fixed cases cover waiting for a closed site.
- `routing/tests/test_unit_assignment.py`: fixed cases with typed-in vans and sites, plus one run of 2,000 random cases that checks what is always true and that all four reasons occur. Expected values are typed in or computed by an independent check in the test.
- `routing/tests/test_route_planner.py`: small fixed cases, and one test against MongoDB: for about a dozen real candidate sites of each county (every n-th one), starting from another of them, each stop must be the nearest one left, asked from the database with `dbc.read_nearest()`. `routing/tests/conftest.py` loads the candidates of `TEST_STATES` into the test database and drops them after. This is the only routing test that needs MongoDB.
- `plan_route()` is tested in `deployments/tests/test_route.py`.

## Traps

- `schedule_visits()` assumes all its sites fit on different days, as `assign_sites()` guarantees. If called with sites that don't fit, it drops some without a warning. In `_route()` that shows as a smaller `VISITS` list than `DOSES` suggests.
- A route's distance in `_route()` follows the scheduled order, not the order from `order_sites()`. They differ when a closed site waits. The doses of a route are the sum for the assigned sites.
- `fits()` only tests sites that are not open on every working day. A site open on every day always fits, so it is left out on purpose. Keep that when you change it.
- `assign_sites()` re-checks each other site's takers after each choice (`can_take()`), because a unit's doses and days shrink. The rank, which is the number of takers and then the doses, is recomputed every round. Don't cache it.
- `fits()` is the one matching step: `find_day()` looks for a free day by augmenting paths. `can_take()` uses it to check a unit's whole set of sites, and `schedule_visits()` to check that a visit today leaves the other sites a later day. A change to `fits()` changes both the split and the schedule.
- `assign_sites()` expects only units that can go, each with its `days`. Since `plan_route()` leaves the others out first, `NO_UNITS` also covers a campaign whose units all became unusable.
- Sites are counted as always open if they have no hours, and a site deleted since the plan was made is passed as such by `plan_route()`.
- A site that routing lists as unassigned is a known limit of the method, not a bug: see "Known limits" in [`docs/routing.md`](../../docs/routing.md).

## To change it

- A new rule for who takes a site: `routing/unit_assignment.py`, in `can_take()` or the ranking. Update `docs/routing.md` "Rules", and the random test in `routing/tests/test_unit_assignment.py`, which re-derives each reason.
- A new reason text: add a constant in `routing/unit_assignment.py`, `why_not()`, the test that counts reasons, and the response description in `server/deployment_endpoints.py` if it lists them. The frontend shows `reason` as the API sends it (`NoVisitWarning()` in `frontend/src/components/RouteView.jsx`).
- Any change to a rule or a reason text: save the routes kept as files again, since nothing compares them with the code: `frontend/src/example/route.json`, `frontend/src/testdata/route.json`, `frontend/src/testdata/routeTooFew.json`, `frontend/src/testdata/routeNoUnits.json`, and the table under "Example" in `docs/routing.md`.
- How working days are counted: `working_days()` in `routing/schedule.py`. `deployments/optimize.py` uses it for the number of sites, so the optimizer and routing change together. Update `deployments/tests/test_route.py` and any optimizer test that depends on the count.
- A different visit order: `routing/route_planner.py`. `_route()` in `deployments/route.py` takes the order as given.
- A new field on a unit or a site: the names come from `mobile_units/query.py` and `candidate_sites/query.py`. Import them there, never type them in.
- Opening hours format: it is checked in `data/checks.py`. `routing/schedule.py` relies on `DAYS`, `START` and `END` from there, and on `HH:MM` text comparing in order.
- Visit fields in the response: `schedule_visits()` makes the visit, `_route()` adds the site and distance, and `server/deployment_endpoints.py` has the model.
