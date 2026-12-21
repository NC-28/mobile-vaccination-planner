---
sources: server/campaign_endpoints.py, server/deployment_endpoints.py, campaigns/lifecycle.py, campaigns/query.py, deployments/, access/optimizer.py, access/cache.py, routing/, server/shared.py, frontend/src/api/client.js, frontend/src/pages/CampaignsPage.jsx, frontend/src/pages/ResultsPage.jsx, frontend/src/components/RunDetails.jsx
checked: 8d37fb8
---

# A plan: optimize, results, route, scenario, compare

This happens when someone with an account presses Optimize on a campaign, then reads its results and route, and tries scenarios. It ends with saved results that the campaign names, up to `MAX_SCENARIOS` scenarios next to them, and a route worked out each time it's asked for. The method is in [From access to a plan](../../ARCHITECTURE.md#from-access-to-a-plan), the statuses in [Campaign lifecycle](../../ARCHITECTURE.md#campaign-lifecycle).

## Steps: optimize

1. `act(campaign, action)` in `frontend/src/pages/CampaignsPage.jsx` calls `runAction()` in `frontend/src/api/client.js`: a POST to `/campaigns/<id>/optimize` with the `?version=` the page was shown.
2. `CampaignOptimize.post()` in `server/deployment_endpoints.py`: `needs(CAMPAIGNS, UPDATE)`, then `get_campaign_to_change()` from `server/campaign_endpoints.py`, which is `check_item()` and `check_version()`. Then `try_change(optimize_campaign, campaign)`, which turns `ValueError` into 400 and `ConflictError` into 409.
3. `optimize_campaign()` in `deployments/optimize.py` calls `next_status(status, OPTIMIZE)` before any work, so only a Draft or an Optimized campaign goes on.
4. `_run()` takes the campaign's `SETTINGS` and an empty `unavailable_site_ids`. `check_settings()` in `campaigns/query.py` checks them and returns the campaign's units, each of which must be the owner's and active. Then it reads, for the campaign's county, the candidate sites (`get_access_candidates()`: loaded and the owner's), the areas (`get_access_areas()`) and the vaccination sites within the radius (`get_access_providers()`).
5. `_limits()` gives the optimizer `max_sites`, the units' working days added up (`working_days()` in `routing/schedule.py`), and the doses, the campaign's or what its units carry if that's less.
6. `simulate()` and `optimize()` in `access/optimizer.py` take out the `unavailable_site_ids` and every candidate site with no capacity, and pick nothing if there are no units. They find the underserved areas, get the coverage matrix through `cached_coverage_matrix()`, pick sites with `select_sites()`, split doses with `allocate_doses()` and work out the `metrics`.
7. Back in `_run()`: `doses_unused` is set again from the doses in the settings, each pick gets its site's name, address and location, and `add_deployment()` stores it all in `deployments`.
8. `save_results()` in `campaigns/query.py` sets Optimized and the new `deployment_id` through `_save()`, only if the campaign is still as it was read. `_save()` deletes the results it named before. If the campaign changed meanwhile, `optimize_campaign()` deletes the new deployment and the answer is 409. After any other error the deployment stays, since the campaign may already name it.
9. The answer is 201 with the deployment. If the Campaigns page is still open, it opens Results with `{ fresh: true }`, which `frontend/src/pages/ResultsPage.jsx` reads once.

## Steps: results and route

1. `getResults()` in `frontend/src/api/client.js` asks for the campaign, its results at `/campaigns/<id>/deployment`, its `/campaigns/<id>/scenarios` and the county's candidate sites.
2. For the run shown, `getRoute()` asks for `/deployments/<id>/route`. `DeploymentRoute.get()` reads the deployment, then its campaign, which `check_item()` checks, so only the campaign's owner gets it.
3. `plan_route()` in `deployments/route.py` reads the owner's units and the sites' opening hours as they are now, then calls `assign_sites()`, `order_sites()` and `schedule_visits()` in `routing/`. A unit deleted or made inactive since stays home. A site deleted since is still visited, as one without opening hours. Sites no unit can take come back under `unassigned`, with the reason. See [routing](../packages/routing.md).

## Steps: scenario and compare

1. The scenario form on the Results page calls `simulate()` in `frontend/src/api/client.js`: a POST to `/campaigns/<id>/simulate` with only the settings to change, and no `?version=`.
2. `CampaignSimulation.post()` reads the campaign with `get_campaign()`, then the body, then calls `simulate_campaign()` in `deployments/optimize.py`.
3. `check_fields()` refuses a setting that isn't in `CAN_CHANGE`. `_run()` then does steps 4 to 7 with the changes. In step 4, right after reading the candidate sites, `_check_unavailable()` refuses ids that aren't among them. A changed radius reads the vaccination sites again for that radius.
4. If the campaign was deleted meanwhile, the scenario is deleted and the answer is 409. Otherwise `delete_old_scenarios()` keeps the newest `MAX_SCENARIOS`. The campaign, its status and its results don't change, whatever its status.
5. To compare, the page lists the results and the scenarios, oldest first, with the settings each came from. It leaves out scenarios of another county, from before the campaign's county changed, and keeps the newest `MAX_SCENARIOS` with its own copy of the number.

## What can go wrong

| What | Where | Status |
| --- | --- | --- |
| No login, or someone else's campaign | `needs()`, `check_item()` | 401, 404 |
| The page's `version` is old | `check_version()` | 409, `CHANGED` |
| The status doesn't allow it, such as optimizing an Approved campaign | `next_status()` | 409, "Can't optimize a campaign that is Approved" |
| A unit is inactive, deleted or someone else's, or a setting is out of range | `check_settings()`, `_units_to_send()` | 400, the reason |
| A scenario names an unknown setting or a site that isn't a candidate of the county | `check_fields()`, `_check_unavailable()` | 400, the reason |
| The campaign changed or was deleted while the optimizer ran | `_save()`, `simulate_campaign()` | 409, `CHANGED`, and nothing is kept |
| Results asked for before the first optimize | `CampaignDeployment.get()` | 404, `NO_RESULTS` |
| A route of a deployment that's gone, or whose campaign is gone or someone else's | `DeploymentRoute.get()` | 404, `NO_DEPLOYMENT` |

## What's saved, and what's worked out on each request

- Read by an optimize: `secrets` and `accounts` (the login, which writes the signing key the first time), `campaigns`, `mobile_units`, `areas`, `counties` (where the search for vaccination sites starts), `candidate_sites` and `vaccination_sites`, loaded and the owner's.
- Saved in `deployments`: for the results and each scenario, the chosen sites with their `site_id`, `new_area_ids`, `gain`, `doses`, name, address and location, the `metrics`, the `settings` they came from, `is_scenario`, and the campaign's id as `campaign_id`. Saved in `campaigns`: the status and `deployment_id`.
- Worked out on each request: a campaign's `version` and `actions` (`as_shown()`), every route, and which units can go.
- Kept in memory: the coverage matrix, in `access/cache.py`, by the exact sites, areas and radius. Each copy of the API has its own. See [Caching](../../ARCHITECTURE.md#caching).
