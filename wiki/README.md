# Wiki of the code

How the code works inside: how the parts connect, what has to stay in step, why, the traps, and where to make a change. It's for whoever changes the code next. What the app does and how it's built are in the [README](../README.md) and [ARCHITECTURE.md](../ARCHITECTURE.md), which these pages link instead of repeating. If a page and the code disagree, the code is right: fix the page.

## Start here

- [Overview](overview.md): where to find what, the rules every part keeps, the shape every package repeats.
- [Glossary](glossary.md): the words the code uses, and the ones easy to mix up, such as the three meanings of "deploy".

## Packages

- [Server](packages/server.md): the API's routes, the order of checks, and how errors become status codes.
- [Security](packages/security.md): accounts, logins, the sign-up check, owners, and the permission rules.
- [Campaigns](packages/campaigns.md): campaigns and their lifecycle, mobile units, and the campaign form.
- [Deployments](packages/deployments.md): running the optimizer on a campaign, results, scenarios, routes, the sample campaign.
- [Access](packages/access.md): who has access, the coverage matrix and its cache, picking sites and splitting doses.
- [Routing](packages/routing.md): which unit visits which site, in what order, on which day.
- [Places](packages/places.md): states, counties, areas, vaccination sites and candidate sites, and their loaders.
- [Data](packages/data.md): `data/db_connect.py`, the shared checks, and `geo/`.
- [Frontend](packages/frontend.md): the app's shell, the API client, the login in the browser, the build, the tests.
- [Frontend pages](packages/frontend-pages.md): each page and the parts they share.

## Flows

- [A request](flows/request.md): from a page to MongoDB and back, with the ways it can be refused.
- [A plan](flows/plan.md): optimize, results, route, scenario, compare.
- [Accounts](flows/accounts.md): sign up, log in, the token and what the browser keeps.
- [Data load](flows/data-load.md): from a downloaded file to MongoDB, the sample campaign, and refreshing a source.

## Across the code

- [Contracts](contracts.md): what two places must agree on, and what breaks when they drift.
- [Data model](data-model.md): each collection's writers, readers, ids, owners, and what's deleted with what.
- [Testing](testing.md): how the tests run, their database, where expected values come from, what GitHub runs.
- [Operations](operations.md): settings by name, running it locally, GitHub's jobs, Vercel, the live data.
- [Decisions](decisions.md): dated choices and what was turned down.
- [Pitfalls](pitfalls.md): traps that cost time before, and how to avoid them.

## Other docs

- [README.md](../README.md): what the app does, how to run it, the API's endpoints.
- [ARCHITECTURE.md](../ARCHITECTURE.md): how it fits together, the permissions table and lifecycle diagram that tests read, and the main decisions.
- [docs/access_model.md](../docs/access_model.md): what counts as access.
- [docs/access_contract.md](../docs/access_contract.md): the optimizer's inputs and outputs.
- [docs/access_algorithm.md](../docs/access_algorithm.md): how sites are picked, with a worked example, its assumptions and limits.
- [docs/routing.md](../docs/routing.md): the rules for routes, an example and the limits.
- [docs/data/geospatial_design.md](../docs/data/geospatial_design.md): the places' collections, queries, loading and checks.
- [docs/InstallingMongoDBOnWSL.md](../docs/InstallingMongoDBOnWSL.md): installing MongoDB on WSL.
- [security/security.md](../security/security.md): what the permission rules must do, how they're built, and why they're in the code.
- [frontend/README.md](../frontend/README.md): running the frontend, its pages, styles, page files, the example plan, the login in the browser, and tests.
- [states/README.md](../states/README.md), [counties/README.md](../counties/README.md), [areas/README.md](../areas/README.md), [vaccination_sites/README.md](../vaccination_sites/README.md), [candidate_sites/README.md](../candidate_sites/README.md): each data package's source files and when they were downloaded.
- [plans/usa_data/README.md](../plans/usa_data/README.md): the plan to cover the whole USA.
- [plans/road_reach/README.md](../plans/road_reach/README.md): the plan to measure reach, routes and sites that people add by road, not built yet.

## How a page is written

- Every page but this one starts with `sources`, the files and folders it describes (a folder counts with its tests), and `checked`, the commit whose code it was last checked against.
- A package page has: what it does in two sentences, then Files, How it connects, Rules it keeps, Tests, Traps and To change it, leaving out what would be empty. A flow page has: when it happens and what it ends with, then Steps, What can go wrong, and What's saved, and what's worked out on each request.
- Write what the code doesn't tell quickly, and link the docs instead of repeating them. Name files by their path from the top folder, functions by their names, and no line numbers. Check every claim in the code. At most 150 lines a page.
- Plain English, short sentences, one word for one thing. Public: no settings' values, and no names of people or accounts.

## Keeping it true

Run `python wiki/check.py` from anywhere in the repo. It fails on a page without `sources` or `checked`, a source git doesn't track, a `checked` that isn't a commit, a link to a missing file or heading, a code span naming a path that doesn't exist, a page this index doesn't link, and a top folder with a makefile or package.json that no page covers. It also lists each page whose sources changed since its `checked` commit, without failing. GitHub runs it in the job `wiki`.

To bring a page up to date: read `git diff <checked> -- <sources>` and the page, fix what's no longer true, and set `checked` to the code's last commit. Commit the code first, then the page.

Merge a pull request with a merge commit, not a squash. A squash leaves the `checked` commits off `master`, and the check then fails with "is not a commit here".
