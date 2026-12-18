---
sources: local.sh, frontend/.env.localapi, frontend/.env.development, frontend/.env.production, common.mk, data/db_connect.py, security/accounts.py, server/shared.py, server/tests/conftest.py, frontend/vite.config.js, frontend/src/dates.js, frontend/src/testdata/setup.js, frontend/src/limits.test.js, frontend/src/pages/PrivacyPage.test.jsx, frontend/src/components/CountyMap.jsx, frontend/src/components/SelectedSitesTable.jsx, frontend/src/styles/map.css, .github/workflows/main.yml, requirements.txt, wsgi.py
checked: e8827bd
---

# Pitfalls

Traps that cost time before, and how to avoid each. Traps inside one package are on its page, and pairs of files that must agree on [contracts](contracts.md).

## Running it on one computer

- `./local.sh` can fail with "bad interpreter" on a checkout with Windows line ends, since the repo has no .gitattributes. Run `bash local.sh`, as the README does. The comment in `frontend/.env.localapi` still says `./local.sh`.
- `flask run`, which `local.sh` uses, reads a `.env` by itself when python-dotenv is installed. It isn't in `requirements.txt`, but another tool can bring it. It fills every setting the shell hasn't set, so a local API can reach the database that `.env` names even if you never loaded `.env`. Set `FLASK_SKIP_DOTENV=1` to stop it.
- A .env written on Windows ends each value with a carriage return. The server strips the values it reads. A new setting must do the same, or `CLOUD_MONGO` with a carriage return quietly means the local database.
- Any `Bearer` login, even a made-up one, sent to a route with `needs()`, makes the API write its signing key into the database it uses, and sign-up and login tries write accounts. Try the API only against a database you can throw away.
- The local database is always `SE_DB` on the default host and port: `connect_db()` calls `MongoClient()` with nothing to change it. So `bash local.sh` without `CLOUD_MONGO` writes into whatever `seDB` that computer has, which may be someone's real data. To use a throwaway database, run a separate MongoDB and point `MONGO_URI` at it, with `CLOUD_MONGO=1`.
- The README's `cp .env.example .env` overwrites a `.env` that's already there, which may hold a real database's connection.
- The API connects to MongoDB on its first read or write, so its log names the database only after that.
- `CLOUD_MONGO=1` has to be on the make line, as in `make load_data CLOUD_MONGO=1`. `common.mk` sets it to 0, and make's own variables win over the shell's.
- `npm run dev`, and a build or preview made the default way, use the live API, as [Running it](../frontend/README.md#running-it) and [Page files](../frontend/README.md#page-files) say. What you change there changes live data, and a build writes the live address into every page file. Use `npm run dev:local` with the API of `local.sh`.

## Tests

- Two test runs at once share `seDB_test` and drop each other's collections. The failures look random: 404s, empty results, a missing index. Run one at a time.
- A server test file reaches the test database only through `endpoints_use_test_db` in `server/tests/conftest.py`, which the files pull in with an autouse fixture. A new file without it runs against the real local database.
- In a second copy of the repo, set `PYTHONPATH` to that copy, or its tests run the other copy's code.
- `make all_tests` lints only each package's own .py files, not its tests/.
- Some tests read docs and backend lines word for word. `frontend/src/limits.test.js` reads lines like `MAX_UNITS = 20` with a pattern, and `frontend/src/pages/PrivacyPage.test.jsx` reads the account `sign_up()` stores and the line that sets `LOGIN_SECONDS` in `security/accounts.py`. Keep those lines in their plain form. See [contracts](contracts.md).
- jsdom has no `showModal`, `close`, `matchMedia`, `scrollTo` or `scrollIntoView`. `frontend/src/testdata/setup.js` stands in for them. A part that uses another browser feature may need one there.
- A browser in New York reads 2027-01-11 as Sunday the 10th unless the date is read as UTC, as `frontend/src/dates.js` does. CI runs in UTC, where the mistake wouldn't show, so the frontend's tests run with `TZ` set to America/New_York.
- A login token holds its username, encoded, so a text search for a name doesn't find it in the saved test login.

## The frontend

- Nobody can sign up through `npm run dev` or a preview: the Turnstile site key works only on the live site, as `frontend/.env.production` says. Log in there instead. On your own computer, the keys in `frontend/.env.localapi` and `.env.example` are Cloudflare's test keys, which let anyone sign up.
- The real 404 and the security headers exist only on Vercel. `vite preview` imitates them.
- A preview of the frontend on Vercel is built with `frontend/.env.production`, so it talks to the live API.
- Leaflet 1.9 fails if the map closes during a zoom animation, so `zoomAnimation` stays off in `frontend/src/components/CountyMap.jsx`. Leaflet's layers use a z-index of up to 1000, so `.map` in `frontend/src/styles/map.css` has `isolation: isolate`.
- GeoJSON has longitude first and Leaflet latitude first. `CountyMap` flips the points itself. The API refuses a point more than `MAX_KM_FROM_COUNTY` from its county, which catches a pair typed the wrong way round.

## Data

- A loaded site whose source row changes gets a new `_id` at the next `make load_data`. Results that chose it still show it, but as gone: its "Leave out" box in `frontend/src/components/SelectedSitesTable.jsx` is off until the campaign is optimized again. `make load_demo` into another database does the same to the sample.
- A change to `data/bkup/demo.json` means saving `frontend/src/example/` again. See [deployments](packages/deployments.md).
- New data means new counts in `README.md` and on the Data page. See [places](packages/places.md).
- Anyone who knows a username can lock its account for 15 minutes at a time. Log in before a demo, not during it, and use `planner` as the example in docs and tests.

## Hosting

- A `pyproject.toml` makes Vercel's Python builder ignore `requirements.txt`. The repo has none: don't add one.
- A redeploy on Vercel builds again the commit it starts from, not the newest. A change to a setting needs a redeploy of the newest deployment.
- The job `build` in `.github/workflows/main.yml` must keep its name, since Vercel waits for it by name.
- GitHub doesn't run `npm run build`, so a broken build shows only on Vercel. Run it before pushing a change to the build, `frontend/index.html` or a page's name.
