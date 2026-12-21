---
sources: deployments/, server/deployment_endpoints.py, data/bkup/demo.json, makefile
checked: 377cb41
---

# Deployments

In this code a "deployment" is a plan's saved results or a scenario, not a release. The package runs the optimizer on a stored campaign, saves what it returns, works out routes from it, and saves and loads the sample campaign. It leaves the optimizer to `access/optimizer.py` ([access](access.md)), who goes where to `routing/` ([routing](routing.md)), and the HTTP layer to `server/deployment_endpoints.py` ([server](server.md)). What the endpoints do is in [Campaigns](../../README.md#campaigns) and [Routes](../../README.md#routes) in the README, and the whole run, step by step, in [plan flow](../flows/plan.md).

## Files

- `deployments/query.py`: the `deployments` collection. `get_deployment()`, `get_scenarios()` (oldest first), `add_deployment()`, `delete_deployment()`, `delete_old_scenarios()`, `delete_deployments()`, and `_of()`. Constants `DEPLOYMENTS_COLLECTION`, `SETTINGS`, `IS_SCENARIO`, `MAX_SCENARIOS`.
- `deployments/optimize.py`: `optimize_campaign()` saves the campaign's current results, `simulate_campaign()` a scenario. `CAN_CHANGE` lists the settings a scenario may change. `_run()` is the shared part, `_limits()` turns units into the optimizer's limits, `_check_unavailable()` checks the sites to leave out.
- `deployments/route.py`: `plan_route()` returns `routes`, one for each active unit in the settings, even one with no visits, and `unassigned`, the chosen sites no unit visits, each with a `reason`.
- `deployments/demo.py`: `save()`, `load()` and `main()` for the sample campaign in `data/bkup/demo.json`, run by `make save_demo` and `make load_demo` with `OWNER` set.
- `server/deployment_endpoints.py`: five endpoints (optimize, current results, simulate, scenarios, route) and their models. It uses `get_campaign()`, `get_campaign_to_change()` and `try_change()` from `server/campaign_endpoints.py`.

## How it connects

- `_run()` takes the campaign's `SETTINGS`, an empty `unavailable_site_ids` and a scenario's changes. `check_settings()` in `campaigns/query.py` checks them and returns the units that go. It reads the county's candidate sites (`get_access_candidates()`: loaded and the owner's), areas (`get_access_areas()`) and vaccination sites (`get_access_providers()`), then calls `simulate()` in `access/optimizer.py`. Inputs and outputs: [docs/access_contract.md](../../docs/access_contract.md).
- `_run()` passes every setting to `simulate()` as a change, but only the keys in `SIM_KEYS` get through. So the units, the dates and the county reach the optimizer only through `_limits()` and the data read for the county, and `objective` not at all.
- `access.optimizer.optimize()` copies the campaign's `id` into the result's `campaign_id`. Every query here finds results and scenarios by it.
- Saving: `optimize_campaign()` stores the deployment, then `save_results()` in `campaigns/query.py` points the campaign at it. `campaigns/query.py` deletes the old results when the campaign names others or goes back to Draft, and `delete_campaign()` calls `delete_deployments()`.
- Routes: `plan_route()` reads units (`get_units()`) and opening hours (`get_hours()`) as they are now, and calls `assign_sites()`, `order_sites()` and `schedule_visits()` in `routing/`. Rules: [docs/routing.md](../../docs/routing.md).
- Writes: only the `deployments` collection. `deployments/demo.py` also writes units and campaigns.

## Rules it keeps

- A stored deployment is never changed. Results are replaced, not edited.
- Every deployment keeps all its `settings`, `unavailable_site_ids` included, `is_scenario`, and each chosen site's name, address and location (`SITE_FIELDS`). So scenarios stay comparable after the campaign is edited, and a site deleted or reloaded with a new id still shows and still gets a route.
- `doses_unused` is set again after the run, from the doses in the settings (a scenario's, if it changed them) minus the doses given, since the optimizer only knew what the units carry.
- `optimize_campaign()` checks the status with `next_status()` before any work. If the campaign changed while the optimizer ran, it deletes the new deployment and raises `ConflictError`.
- A scenario is stored before `simulate_campaign()` looks whether the campaign still exists, so either it or `delete_campaign()` removes it. A change that isn't in `CAN_CHANGE` is refused by `check_fields()`, and `unavailable_site_ids` must be candidate sites the owner can use in the county. Repeated ids are saved once. On a refusal nothing is saved.
- Routes use the units in the order of the settings' `unit_ids`, so equal units always get the same sites. A deleted site is visited as a site with no opening hours.
- `deployments/demo.py`: `save()` writes no owner, account or secret, and refuses an account with no campaigns, or a plan that chose a site that isn't a loaded one, since the file is public. `load()` keeps the saved ids, since the documents name each other, adds only what's missing, and refuses a document that's there but differs, an unknown account, or going over `MAX_UNITS` or `MAX_CAMPAIGNS`.

## Tests

The tests use the test database with the real counties, areas and sites, the sites of `TEST_STATES` only (`deployments/tests/conftest.py`).

- `deployments/tests/test_optimize.py`: `check()` works out the greedy picks, gains, doses and metrics again from MongoDB and the units' fields, and compares. Also saving, conflicts while the optimizer runs, scenarios in every status, `MAX_SCENARIOS`, own sites counting only for their owner, and refused changes. A change to how sites are picked or doses split must change `check()` too.
- `deployments/tests/test_route.py`: each site visited once, distances against MongoDB's own (`$geoNear`), changed or deleted units, opening hours, gone sites, no units.
- `deployments/tests/test_query.py`: the queries, with ids typed in small and capital letters.
- `deployments/tests/test_demo.py`: saving, then loading into another account, gives the same units, campaigns, results, scenarios and routes, and the file names no account.
- Endpoint tests: `server/tests/test_deployments.py`.

## Traps

- `_of()` lowers the id it filters by. MongoDB finds a campaign by an id typed in capitals, but a text match on `campaign_id` wouldn't, so deleting would miss its results. Always filter through `_of()`.
- `get_scenarios()` sorts by id. A made id starts with the second it was made in, which makes it "oldest first".
- Editing a campaign's settings deletes its results but not its scenarios, even when the county changes. They stay, and count toward `MAX_SCENARIOS`. `frontend/src/pages/ResultsPage.jsx` hides the ones from another county.
- A scenario with a wider radius needs the vaccination sites read again for that radius. `_run()` does it. Reusing the campaign's gave wrong results.
- The simulate endpoint uses `get_campaign()`, not `get_campaign_to_change()`, so it ignores `?version=`.
- Results can promise more than the units deliver: the optimizer knows only the total working days and doses, so a chosen site may get no visit while coverage counts it. The route lists it under `unassigned`.
- After `make load_demo` into another database, the loaded sites have other ids than the saved results. The results still show each site, but its "Leave out" box is off (`frontend/src/components/SelectedSitesTable.jsx`) until the campaign is optimized once.
- `make save_demo` and `make load_demo` use the local MongoDB unless `CLOUD_MONGO=1` is on the make line, since `common.mk` sets it to 0.

## To change it

- A new setting a scenario can change: `CAN_CHANGE` in `deployments/optimize.py` and its copy in `frontend/src/pages/ResultsPage.jsx`, `changes_model` in `server/deployment_endpoints.py`, `SIM_KEYS` in `access/optimizer.py` if the optimizer reads it, `docs/access_contract.md`, and `deployments/tests/test_optimize.py`.
- A new field on a deployment or a chosen site: `SITE_FIELDS` in `deployments/optimize.py`, the models in `server/deployment_endpoints.py`, then `data/bkup/demo.json` and `frontend/src/example/` if the sample shows it.
- The sample: run `make save_demo`, then save `frontend/src/example/` again, since `frontend/src/example/example.test.js` compares the two. See [The sample campaign](../../README.md#the-sample-campaign).
- The route's shape: `deployments/route.py`, `route_model` in `server/deployment_endpoints.py`, `frontend/src/example/route.json`, the saved routes in `frontend/src/testdata/`, and [docs/routing.md](../../docs/routing.md).
- The number of scenarios kept: `MAX_SCENARIOS` in `deployments/query.py`, its copy in `frontend/src/pages/ResultsPage.jsx`, and the "newest 20" in `README.md` and `ARCHITECTURE.md`. No test ties the copies together.
