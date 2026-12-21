---
sources: common.mk, makefile, .github/workflows/main.yml, server/tests/conftest.py, frontend/package.json, frontend/vite.config.js, frontend/src/testdata/
checked: 377cb41
---

# Testing

How the tests are built and run, the database they use, and what GitHub runs. The commands are in [Tests](../README.md#tests). Where each package's expected values come from is on its own page under the heading Tests.

## The API

- `make all_tests`, from the top folder, runs `make tests` in each package folder in the order the top `makefile` lists them. `PYTHONPATH` has to be the top folder, so the packages import each other. In a second copy of the repo, set it to that copy, or its tests run the other copy's code.
- `make tests` in a package, from `common.mk`, is flake8 on the package's own .py files, then pytest with branch coverage of that package. flake8 doesn't look into tests/. `make query.py`, say, in a package folder lints that one file and runs its tests/test_query.py.
- The tests need a MongoDB on the default port. They use the database `TEST_DB` (`seDB_test`): query functions take `db=dbc.TEST_DB`, and the endpoint tests use the fixture `endpoints_use_test_db` from `server/tests/conftest.py`, which sends both database names to the test one. Each package's tests/conftest.py loads what it needs, often from the real raw files, and drops it after.
- Two runs at the same time drop each other's collections, since both use `TEST_DB`. The failures look random.
- `common.mk` sets `CLOUD_MONGO` to 0, so `make all_tests` uses the local MongoDB even if the shell says otherwise.
- The fixture `log_in` in `server/tests/conftest.py` stores an account with a made-up hash, since a real one takes long, and signs a login for it.
- Each server test file pulls in `endpoints_use_test_db` through an autouse fixture. A new file without one sends its requests to the real local database.

## Where expected values come from

- The raw files, read through the loaders' `read_*()` functions. Each loader's own tests read the files of `TEST_STATES` only, from `areas/load.py`. `data/tests/test_loaders.py` and the tests of `access/`, `deployments/`, `routing/` and `server/` read the pharmacies and places of `TEST_STATES` only, through the loaders' `codes`, so no test reads every state. Those of `access/`, `deployments/` and `server/` pair them with the areas of the states in `areas/states_on.txt`, which holds only while those are among `TEST_STATES`, and `mobile_units/tests/test_query.py` reads California's areas for a base near Ridgecrest. The checks of every state's data are `make check_data`, which isn't part of `make all_tests`.
- MongoDB's own answers, such as `$geoNear` distances, compared with `geo/distance.py` and the routes.
- A second, slower way: brute force in `routing/tests/`, `naive_matrix()` in `access/benchmark.py`.
- The docs: the permissions table and the lifecycle diagram in `ARCHITECTURE.md`. See [contracts](contracts.md).
- Named constants, and small hand-made examples whose numbers can be checked by hand, such as the worked example in [docs/access_algorithm.md](../docs/access_algorithm.md).
- Inputs can be typed in. Expected numbers are never copied from what the code returned.

## The frontend

- `npm run lint` (oxlint), `npm test` (Vitest), `npm run build`, from `frontend/`. One file: `npx vitest run src/dates.test.js`.
- Tests run in jsdom, set up by `frontend/src/testdata/setup.js`, with `TZ` set to America/New_York in `frontend/vite.config.js`, so a date read in local time shows its mistake.
- No test calls an API. `fakeApi()` in `frontend/src/testdata/fakeApi.js` answers with the saved real answers in `frontend/src/testdata/`, and with a 404 to any request the test didn't list. Cloudflare's widget is faked by `frontend/src/testdata/fakeTurnstile.js`.
- `noProblems()` in `frontend/src/testdata/axe.js` runs axe accessibility checks in many page and part tests.
- Some tests read backend files and docs by paths from `frontend/`, so Vitest has to run from there, in a whole checkout of the repo. See [contracts](contracts.md).
- Wait for a change with `waitFor` or `findBy`, never for a time.

## What GitHub runs

The workflow `Tests` in `.github/workflows/main.yml` runs on every push and pull request to `master`, and by hand.

- Job `build`: Python 3.13, MongoDB in a Docker container, `make dev_env`, `make all_tests`, then Node 22, `npm ci`, `npm run lint` and `npm test`. A Python failure stops the job before the frontend's steps. `make dev_env` installs `requirements-dev.txt`, which includes the exact versions of `requirements.txt` that Vercel installs, but leaves flake8, pytest and pytest-cov unpinned, so a new release of one can fail the job with no change to the code. It doesn't run `npm run build`, so a build that fails shows only on Vercel. Vercel waits for this job before it puts a push live, so it must keep its name.
- Job `wiki`: `python3 wiki/check.py`, with the whole history, so it can find each page's `checked` commit. Vercel doesn't wait for it.

## The wiki's own check

`python wiki/check.py` checks the wiki: every page has `sources` and `checked`, every source is tracked, every `checked` is a commit, links, their headings and paths in code spans exist, every page is in the index, and every top folder with a makefile or package.json is in some page's `sources`. It also lists, without failing, the pages whose sources changed since their `checked` commit. See [the index](README.md).
