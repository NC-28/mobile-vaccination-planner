---
sources: makefile, common.mk, server/endpoints.py, data/db_connect.py, frontend/src/App.jsx, frontend/src/pages.js
checked: 01ae8dd
---

# Overview

Where to find what, the rules every part keeps, and the shape the packages repeat. What the app does is in [README.md](../README.md), and how the parts fit together in [How it fits together](../ARCHITECTURE.md#how-it-fits-together). Read that diagram first.

## Where to find what

| To change | Start in | Then read |
| --- | --- | --- |
| An endpoint, the order of its checks, its status codes | `server/` | [server](packages/server.md), [request flow](flows/request.md) |
| Who may do what | `security/security.py` | [Permissions](../ARCHITECTURE.md#permissions), [security](packages/security.md) |
| Sign-up, login, the lockout | `security/accounts.py`, `security/captcha.py` | [accounts flow](flows/accounts.md) |
| A campaign's fields, checks or lifecycle | `campaigns/query.py`, `campaigns/lifecycle.py` | [campaigns](packages/campaigns.md) |
| The campaign form | `campaigns/form.py`, `examples/form_filler.py` | [campaigns](packages/campaigns.md) |
| Mobile units | `mobile_units/query.py` | [campaigns](packages/campaigns.md) |
| Optimize, scenarios, saved results | `deployments/optimize.py`, `deployments/query.py` | [plan flow](flows/plan.md), [deployments](packages/deployments.md) |
| What the optimizer is given | `deployments/optimize.py`, and `get_access_areas()`, `get_access_providers()` and `get_access_candidates()` in the place packages | [docs/access_contract.md](../docs/access_contract.md) |
| How sites are picked and doses split | `access/optimizer.py` | [access](packages/access.md), [docs/access_algorithm.md](../docs/access_algorithm.md) |
| Who has access, coverage, the cache | `access/baseline.py`, `access/coverage.py`, `access/cache.py` | [access](packages/access.md) |
| Who goes where, and when | `routing/`, `deployments/route.py` | [routing](packages/routing.md), [docs/routing.md](../docs/routing.md) |
| A kind of place, its raw files or its loader | `states/`, `counties/`, `areas/`, `vaccination_sites/`, `candidate_sites/` | [places](packages/places.md), [data load flow](flows/data-load.md) |
| The database layer, shared checks, distances | `data/db_connect.py`, `data/checks.py`, `geo/` | [data](packages/data.md), [data model](data-model.md) |
| The sample campaign | `deployments/demo.py`, `data/bkup/demo.json`, `frontend/src/example/` | [deployments](packages/deployments.md) |
| A page of the site | `frontend/src/pages/`, `frontend/src/components/` | [frontend pages](packages/frontend-pages.md) |
| The API client, the login in the browser, the build, the headers | `frontend/src/api/client.js`, `frontend/src/account.js`, `frontend/vite.config.js`, `frontend/vercel.json` | [frontend](packages/frontend.md) |
| Tests and GitHub's jobs | `common.mk`, `makefile`, `.github/workflows/main.yml` | [testing](testing.md) |
| Settings, hosting, the live data | `.env.example`, `wsgi.py`, `frontend/.env.production` | [operations](operations.md) |

When two places must agree, [contracts](contracts.md) lists both. Words with more than one meaning are in the [glossary](glossary.md).

## Rules every part keeps

Each is explained at the link.

- Only `data/db_connect.py` talks to MongoDB. `access/` and `routing/` take plain data and return plain data, so they can be tested without one. One routing test uses MongoDB only as a second way to find the nearest stop. ([How it fits together](../ARCHITECTURE.md#how-it-fits-together))
- Endpoints are thin. Each package's query.py checks what it stores and raises `ValueError` with the reason, and the endpoint answers 400 with the same words. ([API](../ARCHITECTURE.md#api))
- A route for items people add says what it needs with `needs()`, and `check_item()` answers the same 404 for someone else's item as for a missing one. ([API](../ARCHITECTURE.md#api))
- What a person adds has their username as its `owner`, which the server takes from the login. What `make load_data` loads has none, and nobody can change it in the app. ([Permissions](../ARCHITECTURE.md#permissions))
- A campaign is saved only if it's still exactly as the request read it. Otherwise the answer is 409. ([Campaign lifecycle](../ARCHITECTURE.md#campaign-lifecycle))
- Routes are never saved. Each request works them out again. ([Routes and scenarios](../ARCHITECTURE.md#routes-and-scenarios))
- A coverage matrix is cached by exactly what it depends on, so a stale one is never used. ([Caching](../ARCHITECTURE.md#caching))
- `make load_data` makes the database match the files, with the areas of the states in `areas/states_on.txt` only, writes only what differs, and keeps what people added. Raw files stay as downloaded, but for the OpenStreetMap community centers, which keep only the tags the loader reads. A file made from downloads goes into built_data/, such as the pharmacies of every state. ([Data](../ARCHITECTURE.md#data), [Loading](../docs/data/geospatial_design.md#loading))
- Points are GeoJSON, longitude first. ([Data model](../ARCHITECTURE.md#data-model))
- Expected values in tests come from a real source, never from numbers copied from the code. ([Testing and deployment](../ARCHITECTURE.md#testing-and-deployment), [testing](testing.md))
- What two files must agree on is a named constant that one imports from the other. Where the frontend has to copy a backend value, a comment names the backend file. ([contracts](contracts.md))

## The shape every package repeats

- Each Python package is a top folder with a makefile that sets `PKG` and includes `common.mk`, a tests/ folder, and its modules. The top `makefile` runs each package's tests in turn. See [testing](testing.md).
- A data package (`states/`, `counties/`, `areas/`, `vaccination_sites/`, `candidate_sites/`) has raw_data/ with the downloads, or built_data/ with a file made from them, a load.py with `read_*()` (files to documents, no database) and `load_*()` (through `load_docs()`), and a query.py with the collection's name, its field names and its reads. See [places](packages/places.md).
- A package that stores what people add (`vaccination_sites/`, `candidate_sites/`, `mobile_units/`, `campaigns/`) has in its query.py the `FIELDS` it accepts, a `_check()` that raises `ValueError`, a limit for each account that `add()` from `security/owners.py` enforces, and reads filtered by `owned_by()` or `seen_by()`.
- Each group of endpoints is a RESTX namespace in its own file in `server/`, and its models use the field names of the package it calls.
- A field name is a constant in the package that stores it, such as `LOCATION` in `data/db_connect.py`. Other packages import it rather than type it. The exception is `access/`, which types the field names of [docs/access_contract.md](../docs/access_contract.md) as text.
- The frontend is one React app. `frontend/src/App.jsx` has the routes and `frontend/src/pages.js` the pages' addresses and titles, and each page reads the API through `frontend/src/api/client.js`. See [frontend](packages/frontend.md).
