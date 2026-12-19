---
sources: requirements.txt, wsgi.py, makefile, server/endpoints.py, server/campaign_endpoints.py, campaigns/query.py, data/checks.py, data/db_connect.py, access/baseline.py, security/accounts.py, security/captcha.py, deployments/query.py, deployments/route.py, deployments/demo.py, frontend/package.json, frontend/src/App.jsx, frontend/src/components/AccountForm.jsx, frontend/src/components/FieldsForm.jsx, frontend/vite.config.js, frontend/src/styles/values.css
checked: 05c5c0f
---

# Decisions

Choices about the code, when they were made, and what was turned down. Where a decision itself is described elsewhere, the row links there and adds only the date and what was turned down. Written elsewhere in full:

- The county shown, the areas, the default radius, whom a plan reaches, what it optimizes, and the doses a site gets: [Decisions](../ARCHITECTURE.md#decisions) in ARCHITECTURE.md.
- Why the permission rules are in the code: [security/security.md](../security/security.md).
- How the data would cover the whole USA: [Decisions](../plans/usa_data/README.md#decisions) in the USA data plan.

## Hosting and setup

| Date | Decision | Turned down |
| --- | --- | --- |
| 2026-12-14 | Host the API and the frontend on Vercel, as two projects. The API's entry point is `wsgi.py` | the server the app ran on before |
| 2026-12-16 | Vercel puts a push live only once the job `build` has passed | going live on every push |
| 2026-12-16 | Pin every Python package to an exact version in `requirements.txt`, since Vercel installs them at every deploy. Flask, Werkzeug and flask-restx were raised for known security problems | leaving `flask_cors` and `pymongo` without a version |
| 2026-12-16 | Remove the makefile targets `prod`, `github` and `docs`: `prod` committed everything and pushed, which now puts it live, and `docs` never worked | keeping them |

## The API

| Date | Decision | Turned down |
| --- | --- | --- |
| 2026-12-14 | A value becomes a shared named constant only where two modules must agree, such as a field one writes and another reads. A string used in one file stays as it is | replacing every literal |
| 2026-12-15 | A campaign action is a POST to `/campaigns/<id>/<action>`. `optimize` has its own route and isn't in `PUBLIC_ACTIONS`, so no campaign is Optimized without results | one route for all actions |
| 2026-12-15 | A campaign names its units and a first and last day, and the API works out the most sites and the doses from them | the old inputs `mobile_units` and `max_sites` |
| 2026-12-15 | A date must be a real YYYY-MM-DD that comes back the same, since Python also reads 20270111. Past dates are allowed, so a running campaign can still be edited | refusing past dates |
| 2026-12-15 | A campaign's `version` is a hash of its fields, so nothing new is stored, and sending it is optional, so curl works without it. See [Campaign lifecycle](../ARCHITECTURE.md#campaign-lifecycle) | |
| 2026-12-15 | Routes are worked out on each request. See [Routes and scenarios](../ARCHITECTURE.md#routes-and-scenarios) | saving the route when a plan is made |
| 2026-12-15 | The access check stops at the first site in range | measuring every site |
| 2026-12-16 | The access check skips sites whose latitude alone is too far | measuring every site |
| 2026-12-16 | A campaign keeps its current results and its newest 20 scenarios. See [Campaign lifecycle](../ARCHITECTURE.md#campaign-lifecycle) | keeping every older result until the campaign is deleted, the rule of 2026-12-15 |
| 2026-12-16 | The API accepts 0 doses and plans nothing, while the form asks for at least 1 | refusing 0 in the API |
| 2026-12-16 | The browser may keep the CORS answer for two hours, the most Chrome allows | asking before every request with a login |

## Accounts

| Date | Decision | Turned down |
| --- | --- | --- |
| 2026-12-16 | Anyone can sign up, with no admin and no password reset. See [Permissions](../ARCHITECTURE.md#permissions). Nothing is shared between accounts, and there's no password change, account deletion or email | the design of 2026-12-15, with an invite code, an admin and a reset command |
| 2026-12-16 | The API makes its own signing key and keeps it in `secrets` | a key set by hand, since a blank one still signs |
| 2026-12-16 | A login is a signed token with a code from the password hash, made with what Flask already brings: itsdangerous and Werkzeug. Turnstile is asked with Python's urllib. Logins can't be ended one at a time: deleting the key ends them all | new packages, and stored sessions |
| 2026-12-16 | A username is stored in small letters as the `_id`. A password has 12 to 128 characters. A wrong password is counted before the hash is checked | a minimum of 15 characters |
| 2026-12-16 | An unknown username is answered sooner than a wrong password, since sign-up shows which names are taken anyway | |
| 2026-12-16 | The sign-up form doesn't check the longest password, since a browser would cut a longer one without a word. The API still refuses it | |
| 2026-12-16 | Cloudflare Turnstile checks that a person signs up, as the last check, since a proof works once | Vercel BotID, whose server part is JavaScript; Vercel's bot protection, which would block curl; email confirmation |
| 2026-12-16 | The example account in docs, tests and saved answers is `planner`, since anyone who knows a real username can lock it | real usernames |

## Data

| Date | Decision | Turned down |
| --- | --- | --- |
| 2026-12-16 | `make load_data` writes only what differs, so ids stay and people's own sites stay. See [Data](../ARCHITECTURE.md#data) | dropping each collection and loading it again, as before, which gave every loaded site a new id |
| 2026-12-17 | The area files of every state are in the repo, and `areas/states_on.txt` says which states are loaded. The checks of every state's data are `make check_data`, run at each refresh, and the tests read a few states. See the [USA data plan](../plans/usa_data/README.md#decisions) | loading every area file that's there; checking every state on each push |
| 2026-12-16 | `make save_demo` saves one account's sample without its owner, and refuses a plan that uses a site only that account sees, since the repo is public | backing up everyone's data |

## The frontend

| Date | Decision | Turned down |
| --- | --- | --- |
| 2026-12-15 | The map uses Leaflet directly, and works without the streets behind it | react-leaflet, whose license doesn't go with the GPL |
| 2026-12-15 | One form component builds every form from a description, the campaign form from `GET /campaigns/form`. The browser checks only simple limits | a form written by hand for each |
| 2026-12-17 | Colors, type sizes and corners only in `frontend/src/styles/values.css`. See [Styles](../frontend/README.md#styles) | |
| 2026-12-17 | Visitors start on the home page, and people with a login on Campaigns | starting visitors on the map, the rule of 2026-12-16 |
| 2026-12-18 | The build writes an HTML file for each public page. See [Frontend](../ARCHITECTURE.md#frontend) | one page for every address |
| 2026-12-18 | Titles in Montserrat, text in Public Sans, and no dark mode | National Park for titles, whose round ends didn't match the logo |
