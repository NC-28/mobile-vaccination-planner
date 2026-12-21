---
sources: data/db_connect.py, states/query.py, counties/query.py, areas/query.py, vaccination_sites/query.py, candidate_sites/query.py, mobile_units/query.py, campaigns/query.py, deployments/query.py, security/accounts.py, security/owners.py
checked: 377cb41
---

# Data model

Who writes and reads each collection, its ids and indexes, who owns what, and what's deleted with what. The fields are listed in [Data model](../ARCHITECTURE.md#data-model), and the places' fields and rules in [Collections](../docs/data/geospatial_design.md#collections). All collections are in one database, `SE_DB`, and tests use `TEST_DB`: see [data](packages/data.md).

## Collections

| Collection | Written by | Read by | `_id` |
| --- | --- | --- | --- |
| `states` | `states/load.py` | `states/query.py`, for `/states` | the state's FIPS |
| `counties` | `counties/load.py` | `counties/query.py`, `vaccination_sites/query.py` (a site must be near its county's center or one of its areas; the center also starts the search for providers), `mobile_units/query.py` (a base must be near some county's center or the nearest area), `campaigns/form.py` | the 5-digit county FIPS |
| `areas` | `areas/load.py` | `areas/query.py`, `campaigns/query.py` (a county must have areas), `campaigns/form.py`, the two site packages, `mobile_units/query.py` (the nearest area, by the index on `location`) | the 11-digit GEOID |
| `vaccination_sites` | `vaccination_sites/load.py` (no owner), and people through `/vaccination-sites` | `vaccination_sites/query.py`: the map, the access reports, the optimizer | made by MongoDB |
| `candidate_sites` | `candidate_sites/load.py` (no owner), and people through `/candidate-sites` | `candidate_sites/query.py`: the map, the optimizer, routes (opening hours), `deployments/demo.py` | made by MongoDB |
| `mobile_units` | people, through `mobile_units/query.py` | `campaigns/query.py` (which units go), `deployments/route.py` | made by MongoDB |
| `campaigns` | people, through `campaigns/query.py` | `server/campaign_endpoints.py`, `deployments/` | made by MongoDB |
| `deployments` | `deployments/optimize.py` and `deployments/demo.py`, through `deployments/query.py`. Deleted by `campaigns/query.py` | `server/deployment_endpoints.py`, `deployments/demo.py` | made by MongoDB |
| `accounts` | `security/accounts.py` | `security/accounts.py`, and `deployments/demo.py`, which checks that the account exists | the username in small letters |
| `secrets` | `security/accounts.py`, the first time a login is made or read | `security/accounts.py` | one document, `SIGNING_KEY` |

`deployments/demo.py` also writes `mobile_units`, `campaigns` and `deployments` for `make load_demo`, with the ids saved in `data/bkup/demo.json`.

- `make load_data` touches only the five place collections, and in the two site collections only the documents without an owner. It never changes `mobile_units`, `campaigns`, `deployments`, `accounts` or `secrets`.
- The API's `id` is `_id` as text. `id_filter()` turns it back, and text that isn't an ObjectId matches nothing, so a bad id gets a 404.
- A deployment never changes once stored. A campaign's `deployment_id` names its current results, and is `None` for a Draft. Its scenarios are the deployments with its id as `campaign_id` and `is_scenario` true.
- Loaded sites bring no `_id`. `load_docs()` matches them by their whole contents, so an unchanged site keeps its `_id`, and a site whose row changed is written again with a new one.

## Indexes

- The five loaded collections get a 2dsphere index on `location` from `load_docs()`. The nearest and radius queries in `data/db_connect.py` need it. A database where `make load_data` never ran has no index, and those queries fail.
- `areas`, `vaccination_sites` and `candidate_sites` also get an index on `county_fips`, which their loaders give `load_docs()` as `index`: most lookups go by county, and without it each would read the country's documents. No other index is made. The username is unique because it's the `_id`.

## Owners

- What people add has `owner`, their username, set by `add()` in `security/owners.py` from the login. Loaded sites have no `owner` field, and `owned_by(None)` finds them.
- `seen_by(username)` is what a person sees: loaded sites and their own. `owned_by(username)` is only their own: their units and campaigns.
- Items are tied to the username, not to the account's document. No route deletes an account. If one is deleted in the database, its items stay, and an account made later with the same name owns them.
- `campaigns` and `mobile_units` from before accounts have no owner, and nobody can see them.

## What's deleted with what

| When | What goes too | Where |
| --- | --- | --- |
| A campaign is deleted | all its deployments: results and scenarios | `delete_campaign()`, `delete_deployments()` |
| A campaign goes back to Draft, or is optimized again | the results it named before, but not its scenarios, which stay and count toward `MAX_SCENARIOS` | `_save()` in `campaigns/query.py` |
| A scenario is saved | the oldest beyond `MAX_SCENARIOS` | `delete_old_scenarios()` in `deployments/query.py` |
| A mobile unit is deleted | nothing: campaigns that name it can't be optimized until it's taken out | `_units_to_send()` in `campaigns/query.py` |
| A site is deleted or changed | nothing saved: results keep each chosen site's name, address and location. The coverage cache is emptied | the two site packages' query.py |
| The signing key is deleted | every login ends | `_signing_key()` in `security/accounts.py` |

## Limits

| Limit | Constant |
| --- | --- |
| Own sites of each kind, per account | `MAX_OWN_SITES` in `vaccination_sites/query.py` |
| Mobile units, per account | `MAX_UNITS` in `mobile_units/query.py` |
| Campaigns, per account | `MAX_CAMPAIGNS` in `campaigns/query.py` |
| Scenarios, per campaign | `MAX_SCENARIOS` in `deployments/query.py` |
| Characters in a name or an address | `MAX_TEXT` in `data/checks.py` |
| Days from a campaign's first day to its last | `MAX_DAYS_APART` in `campaigns/query.py` |
| A request body | `MAX_BODY_BYTES` and `MAX_LEVELS` in `server/shared.py` |

The limits per account are counted after storing, so many requests at once can't pass them. See [security](packages/security.md).
