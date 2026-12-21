---
sources: ARCHITECTURE.md, README.md, vaccination_sites/README.md, candidate_sites/README.md, security/accounts.py, server/account_endpoints.py, frontend/src/pages/PrivacyPage.test.jsx, security/tests/architecture.py, server/tests/test_permissions.py, campaigns/tests/test_lifecycle.py, frontend/src/limits.js, frontend/src/limits.test.js, frontend/src/pages/DataPage.test.jsx, frontend/src/testdata/, frontend/src/example/, data/bkup/demo.json, frontend/vercel.json, frontend/src/vercel.test.js, frontend/src/pages.js, frontend/src/api/client.js, docs/access_contract.md, .github/workflows/main.yml
checked: 0c6060a
---

# What has to stay in step

Places that must agree, what checks them, and what breaks when they drift apart. Where nothing checks a pair, change both sides in the same commit.

## Docs that tests read word for word

| What | Read by | Breaks when |
| --- | --- | --- |
| The first table under the heading "Permissions" in `ARCHITECTURE.md` | `read_table()` in `security/tests/architecture.py`, used by `security/tests/test_security.py` and `server/tests/test_permissions.py` | the table disagrees with `security/security.py` or with what a route answers, or the heading, the columns Create, Read, Update and Delete, a feature's backticks, or the words Everyone, With an account, Its owner, Nobody and loaded change |
| The diagram under "Campaign lifecycle" in `ARCHITECTURE.md` | `campaigns/tests/test_lifecycle.py` | the diagram and `STATE_TABLE` in `campaigns/lifecycle.py` disagree, the start stops being Draft, or an action gets two arrows from one state |
| The sentence with "it always reaches at least 63% of the people" in `ARCHITECTURE.md` | `frontend/src/limits.test.js` | it's reworded, or wrapped onto two lines, since this test reads the text as it is, or `GREEDY_SHARE` in `frontend/src/limits.js` changes alone |
| The counts in `README.md`, such as "5,411 census tracts" and "4,674 pharmacies in New York" | `frontend/src/pages/DataPage.test.jsx` | new data changes `README.md`, `SOURCES` in `frontend/src/pages/DataPage.jsx` and `ROWS` in the test, but not all three together |
| The dates in `vaccination_sites/README.md` ("networks as of", "registry as of") and `candidate_sites/README.md` ("school year ..., published", "characteristics of", "program for ..., published", "directory of", "Public Libraries Survey", "Each file is a query response saved as downloaded on", "data as of") | `frontend/src/pages/DataPage.test.jsx` | the phrase around a date is reworded, or a date changes without the Data page. This test joins lines, so wrapping doesn't matter |
| The links on the Data page | `frontend/src/pages/DataPage.test.jsx` | a link isn't in `ARCHITECTURE.md` or one of those two READMEs |
| FEMA's playbook link, `FEMA_PLAYBOOK` | `frontend/src/limits.test.js` | `candidate_sites/README.md` no longer has it |
| The account `sign_up()` stores, and the line that sets `LOGIN_SECONDS`, in `security/accounts.py` | `frontend/src/pages/PrivacyPage.test.jsx` | either is reworded, or the file mentions email |

Nothing checks the limits that the docs type in words: in `ARCHITECTURE.md` and `README.md`, 100 sites, 20 units, 20 campaigns, the newest 20 scenarios, 7 days, 10 wrong passwords, 15 minutes, 200 characters and 1 MB, and in `server/account_endpoints.py` the login's docstring and the token's description. Nor is the README's table of endpoints checked against the routes. Change them with `MAX_OWN_SITES`, `MAX_UNITS`, `MAX_CAMPAIGNS`, `MAX_SCENARIOS`, `LOGIN_SECONDS`, `MAX_WRONG`, `LOCK_SECONDS`, `MAX_TEXT` or `MAX_BODY_BYTES`.

The wiki's own check, in the job `wiki`, also fails when a heading that a wiki page links to is renamed, in these docs or any other.

## The 250 doses a site

- The value is `DEFAULT_CAPACITY` in `candidate_sites/query.py`, from FEMA's playbook for a mobile clinic's day, which `candidate_sites/README.md` cites. `candidate_sites/load.py` gives it to every loaded candidate site.
- It reaches a plan only through the `capacity` stored on each loaded candidate site, so a new value takes effect at the next `make load_data`, which writes every loaded candidate site again with a new id. See [data model](data-model.md).
- Read from it: `doses_per_site` in `GET /campaigns/form` (`campaigns/form.py`), which the form's hint and `frontend/src/components/CampaignHints.jsx` show. Copied and tested: `DOSES_PER_SITE` in `frontend/src/limits.js`, shown on the How it works and Data pages. Saved: `frontend/src/testdata/form.json`.
- Typed in, with nothing to keep them in step: the Decisions of `ARCHITECTURE.md`, `candidate_sites/README.md`, `docs/data/geospatial_design.md`, `docs/routing.md`, the hint in `frontend/src/pages/FormParts.jsx`, and the tests `frontend/src/pages/DataPage.test.jsx`, `frontend/src/pages/HowPage.test.jsx`, `frontend/src/pages/CampaignsPage.test.jsx` and `frontend/src/components/Field.test.jsx`.

## Backend values the frontend copies

- Checked by `frontend/src/limits.test.js`, which reads each backend line with a pattern, a name, an equals sign and a number or a product, so a type annotation or a value worked out from another constant breaks it: `MAX_CAMPAIGNS`, `MAX_UNITS`, `MAX_OWN_SITES`, `LOGIN_DAYS` (from `LOGIN_SECONDS`) and `DOSES_PER_SITE` (from `DEFAULT_CAPACITY` in `candidate_sites/query.py`), all in `frontend/src/limits.js`.
- Not checked, so change both sides: the endpoint paths and answer keys in `frontend/src/api/client.js`, `MAX_DAYS_APART` in `frontend/src/dates.js`, and the copies named in the traps of [frontend pages](packages/frontend-pages.md), such as `MAX_SCENARIOS` and `CAN_CHANGE` in `frontend/src/pages/ResultsPage.jsx`. Each has a comment that names the backend file.
- Not copied at all: the campaign form. The frontend builds it from `GET /campaigns/form`, which also gives `doses_per_site`. See [campaigns](packages/campaigns.md).

## Saved answers and the example plan

- `frontend/src/testdata/`: real answers of the API, used by the frontend's tests in its place. When an answer's shape changes in `server/`, these files are out of date, and the frontend's tests still pass on the old shape. Save them again from the API.
- `data/bkup/demo.json`: the sample campaign, written by `make save_demo`. `deployments/tests/test_demo.py` checks that saving and loading give another account the same plan, on a file of its own.
- `frontend/src/example/plan.json` and `frontend/src/example/route.json`: the sample's results and route, as the API gave them. `frontend/src/example/example.test.js` checks them against `data/bkup/demo.json`, the example's areas against `frontend/src/testdata/areas.json`, and its grid against `makeGrid()` of the saved sites. A change to the sample, or to Broome's saved answers, means saving the example again.

## Names across packages

- A field name is a constant in the package that stores it, and others import it: `LOCATION` in `data/db_connect.py`, `OWNER` in `security/security.py`, the campaign fields in `campaigns/query.py`, the unit fields in `mobile_units/query.py`, `AVAILABILITY` in `candidate_sites/query.py`, `DAYS`, `START` and `END` in `data/checks.py`, and the optimizer's keys in `access/optimizer.py`.
- The optimizer's input and output are in [docs/access_contract.md](../docs/access_contract.md). `access/optimizer.py`, the `get_access_*()` functions of the place packages and `deployments/optimize.py` change with it.
- `working_days()` in `routing/schedule.py` counts both how many sites a plan may have and the days a route can use. See [routing](packages/routing.md).
- `MAX_KM_FROM_COUNTY` in `counties/query.py` is used by the pharmacy loader and its build step in `vaccination_sites/build.py`, the checks of both site packages, check 10 of `data/state_checks.py`, and the check of a unit's base in `mobile_units/query.py`. The places' loader doesn't use it: a place keeps its source's county however far.

## Hosting

- The job `build` in `.github/workflows/main.yml` has to keep its name: Vercel's deployment checks, set outside the repo, wait for it. See [operations](operations.md).
- A private page is in `PRIVATE_PATHS` in `frontend/src/pages.js`, in `privatePages` in `frontend/src/App.jsx`, and has a rewrite in `frontend/vercel.json`. `frontend/src/vercel.test.js` checks that every page has a file or a rewrite.
- The Content-Security-Policy in `frontend/vercel.json` names the API of `frontend/.env.production`, Cloudflare's script (`SCRIPT_URL` in `frontend/src/components/PersonCheck.jsx`) and the street tiles (`STREETS_URL` in `frontend/src/streets.js`). `frontend/src/vercel.test.js` checks all three, and that nothing else from outside is allowed.
- `frontend/src/pageWords.js` has a public page's first words, which the build writes into its file. They must match what the page shows first.
- `wsgi.py` exposes `app` from `server/endpoints.py`, where Vercel looks for it.
- `.python-version` and the Python version in `.github/workflows/main.yml` should name the same Python. Nothing checks them.
