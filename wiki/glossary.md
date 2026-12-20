---
sources: data/db_connect.py, campaigns/lifecycle.py, campaigns/query.py, docs/access_contract.md, deployments/query.py, deployments/optimize.py, deployments/route.py, frontend/src/pages/HowPage.jsx, frontend/src/grid.js, access/optimizer.py, access/baseline.py, access/coverage.py, access/validation.py, candidate_sites/query.py, routing/schedule.py, server/campaign_endpoints.py, security/accounts.py, security/owners.py, security/captcha.py, security/security.py
checked: 01ae8dd
---

# Glossary

The words the code uses, their names in the code, and the ones that are easy to mix up. The site's own words are in the list at the end of its How it works page (`frontend/src/pages/HowPage.jsx`): this page uses the same ones.

## Three meanings of "deploy"

| Word | What it is | In the code |
| --- | --- | --- |
| Deployment | A plan's saved results, or a scenario: one document in the `deployments` collection | `deployments/query.py`, a campaign's `deployment_id` |
| `deploy` | The campaign action that moves an Approved campaign to Deployed | `DEPLOY` in `campaigns/lifecycle.py` |
| A deployment on Vercel | A release of the site or the API | not in the code: see [operations](operations.md) |

A Deployed campaign has nothing to do with Vercel, and a deployment of a campaign is not a release.

## Places

| Word | Meaning | In the code |
| --- | --- | --- |
| Area | A census tract, counted as one point: the middle of where its people live | collection `areas`, `_id` its 11-digit GEOID |
| County, state | Where every area and site belongs. A campaign plans for one county | `county_fips` (5 digits), `state_fips`, collections `counties` and `states` |
| Access | A vaccination site that's active is within the radius of an area's point, in a straight line | `area_has_access()` in `access/baseline.py` |
| Underserved | An area without access | `underserved_areas()` in `access/baseline.py` |
| Radius | The service radius in km | `radius_km` on a campaign, `?radius=` in the API, `DEFAULT_RADIUS_KM` in `access/validation.py` |
| Vaccination site | A pharmacy in Medicare's drug plan networks, or one a person added. The optimizer calls it a provider | collection `vaccination_sites`, `get_access_providers()` |
| Candidate site | A place that could host a clinic for a day: a school, library, college, town hall or community center. The site's pages call it a place | collection `candidate_sites`, `SITE_TYPES` in `candidate_sites/query.py` |
| Loaded, own | A loaded item came from `make load_data` and has no owner. An own item was added by a person and has their `owner` | `owner`, `owned_by()` and `seen_by()` in `security/owners.py` |
| Square | A letter and a number, like C4, to find something on the map | `frontend/src/grid.js` |

## Plans

| Word | Meaning | In the code |
| --- | --- | --- |
| Mobile unit | A vehicle and its crew, with a base, working days and hours, and the doses it carries | collection `mobile_units`: `base_location`, `operating_window`, `dose_capacity`, `active` |
| Campaign | A county, a first and last day, a number of doses and the mobile units that go | collection `campaigns`: `county_fips`, `first_day`, `last_day`, `available_doses`, `unit_ids`, `radius_km` |
| Status, action | Where a campaign is in its lifecycle, and what moves it on | `STATE_TABLE` in `campaigns/lifecycle.py`. See [Campaign lifecycle](../ARCHITECTURE.md#campaign-lifecycle) |
| Optimize | Run the optimizer on a campaign and save its current results | `optimize_campaign()` in `deployments/optimize.py`, `/campaigns/<id>/optimize` |
| Results | A campaign's current deployment | the deployment its `deployment_id` names |
| Scenario | The same campaign with other settings, saved next to it to compare. The API calls running one "simulate" | a deployment with `is_scenario` true, `simulate_campaign()`, `/campaigns/<id>/simulate` |
| Settings | What a plan came from: the campaign's settings with a scenario's changes | `SETTINGS` in `campaigns/query.py`, `settings` on a deployment |
| Coverage matrix | For each candidate site, the underserved areas within the radius | `coverage_matrix()` in `access/coverage.py` |
| Gain | The people a site newly reaches, given the sites picked before it | `marginal_gain()` in `access/optimizer.py` |
| Selected sites | The candidate sites a plan picked, each with its doses | `selected_sites` in a deployment |
| Doses | The campaign's `available_doses`, a unit's `dose_capacity` for the whole campaign, and the `doses` each selected site gets | see [docs/access_contract.md](../docs/access_contract.md) |
| Capacity | A candidate site's `capacity` is the doses of its one clinic day: 250 for a loaded one, FEMA's figure for a mobile clinic, or what a person gives their own. A vaccination site's `capacity` isn't used by the optimizer | `DEFAULT_CAPACITY` in `candidate_sites/query.py`, and another in `vaccination_sites/load.py` |
| Max sites | How many visits the units can make in the campaign, each unit's working days added up: the most sites a plan can pick | `max_sites`, `_limits()` in `deployments/optimize.py` |
| Hours | Days and a start and end time | a candidate site's `availability`, a unit's `operating_window`, both checked by `check_hours()` in `data/checks.py` |
| Metrics | The share of people with access before and after, the people added, the doses given and left | `metrics` in a deployment |
| Route | For each mobile unit, its visits in order, with a date each | `plan_route()` in `deployments/route.py` |
| Visit | One unit at one site on one day | `schedule_visits()` in `routing/schedule.py` |
| Unassigned | A selected site that no unit can visit, with the reason | `unassigned` in a route |
| Version | A short hash of a campaign's fields, to refuse a change to one that changed since | `version_of()` in `server/campaign_endpoints.py` |

## Accounts

| Word | Meaning | In the code |
| --- | --- | --- |
| Account | A username and a password hash | collection `accounts`, `_id` the username in small letters |
| Login, token | A signed text that says who sends a request, for 7 days. The browser keeps it as its login | `make_login()`, `read_login()` in `security/accounts.py`, the `Authorization` header |
| Signing key | What logins are signed with. The API makes it the first time it needs one | collection `secrets` |
| Proof | What Cloudflare Turnstile gives a person on the sign-up form | `captcha_token` in the sign-up body, `check()` in `security/captcha.py` |
| Owner | The username of whoever added an item | `OWNER` in `security/security.py` |

## One name, different things

- `SETTINGS` in `campaigns/query.py` is the list of fields a plan depends on. `SETTINGS` in `deployments/query.py` is the name of a deployment's `settings` field.
- `DEPLOYMENT_ID` is a campaign's field in `campaigns/query.py`, a key of the route's answer in `deployments/route.py`, and a part of the path in `server/deployment_endpoints.py`.
- `CAMPAIGN_ID` is a deployment's field in `access/optimizer.py`, and a part of the path in `server/campaign_endpoints.py`.
