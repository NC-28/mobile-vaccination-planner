---
sources: frontend/src/, frontend/vite.config.js, frontend/vercel.json, frontend/package.json, frontend/index.html, frontend/README.md
checked: 17df776
---

# Frontend: shell, API client, build and tests

The React app in `frontend/`: what holds the pages together, how it talks to the API, how the build writes a file for each page, and how it's tested. The pages and their parts are on [frontend pages](frontend-pages.md). [frontend/README.md](../../frontend/README.md) says how to run it and which API each command uses, and [Frontend](../../ARCHITECTURE.md#frontend) in ARCHITECTURE.md what the build and the example do.

## Files

- `frontend/src/main.jsx`, `frontend/src/App.jsx`: `frontend/src/main.jsx` calls `preloadPage()` for the current address, then renders `App` in `BrowserRouter`. `App` holds the picked county (`DEFAULT_COUNTY`, kept across pages, read from and written to `?county=` with `COUNTY_PARAM` and `isCounty()`), loads the campaign form once with `useLoad(getForm)` and passes it down, and builds the routes. `lazyPage()` makes a page that loads when opened and registers it for `preloadPage()`. `PageChange` moves focus to the `h1` after a page change. `ToLogin` sends a visitor to `/login?next=...`.
- `frontend/src/pages.js`: each page as `{path, title, lead}` (`HOME`, `MAP`, `SITES`, `LOGIN`, ...), `PAGES` (public), `PRIVATE_PATHS`, and `countyPath()`, `resultsPath()`, `sheetsPath()`. No JSX, because the build reads it.
- `frontend/src/pageWords.js`: what only the build and lazy pages need: `WORDS` (kind, heading, lead, description, chunk, hidden for each public path), `OTHERS` (the private-pages file and the 404 file), `fileOf()`. Also the lead texts of the text pages.
- `frontend/src/api/client.js`: every call to the API. `send()` is the only place that uses `fetch`. Also the endpoint path constants, the response key constants (`SITES_KEY`, `AREAS_KEY`, ...), and one function per endpoint (`getAreas()`, `getResults()`, `runAction()`, `getRoute()`, `addRecord()`, ...). `getPlaces()` makes the "where a unit starts" list. `frontend/src/api/paths.js` has `FORM_PATH` alone, so the build can import it.
- `frontend/src/account.js`: the login (`getAccount()`, `setAccount()`, `useAccount()`, `useLoginEnded()`), kept in `localStorage` under `ACCOUNT_KEY`.
- `frontend/src/useLoad.js`: `useLoad(load, arg)` returns `{data, error, loading, reload}`. `frontend/src/useBaseLabel.js` names a unit's base from the sites of its nearest county. `frontend/src/useMedia.js` has `useMedia()` and `PHONE`.
- `frontend/src/form.js`: input type names and `toTyped()` / `toValue()`, which turn a field from `GET /campaigns/form` into what the form holds and back. `WEEK` is here.
- `frontend/src/format.js`: every text format: `formatCount()`, `formatSetting()`, `formatHours()`, `formatKm()`, `formatName()` (writes names in capitals normally), `areaName()`, `townsOf()` and `nearTown()`. `frontend/src/answer.js`: the map's sentences (`answer()`, `planAnswer()`, `countyName()`). `frontend/src/dates.js`: `formatDate()`, `checkDays()`, `weekdays()`. `frontend/src/next.js`: `safeNext()`. `frontend/src/units.js`: mobile unit labels and `withUnits()`, which puts the units into the form's choices.
- `frontend/src/grid.js`: `makeGrid()` and `squareOf()`, the squares of a county, and `distanceKm()`. `frontend/src/dots.js`: dot size and kind (`areaRadius()`, `kindOf()`, `countPeople()`, `sitesOfAreas()`), shared by the live map and the fixed maps. `frontend/src/streets.js`: gray street tiles without Leaflet (`tilesFor()`, `drawGray()`). `frontend/src/marks.js`: Leaflet add-ons (`GrayStreets`, `Square`); it imports Leaflet, so only the map code may import it.
- `frontend/src/limits.js`: copies of backend limits (`MAX_CAMPAIGNS`, `MAX_UNITS`, `LOGIN_DAYS`, `DOSES_PER_SITE`, `GREEDY_SHARE`, ...). `frontend/src/logo.js`: the logo outlines. `frontend/src/example/`: the saved example plan (`frontend/src/example/plan.json`, `frontend/src/example/route.json`), `frontend/src/example/example.js` (worked-out numbers), `frontend/src/example/county.js` (the name alone, for the build).
- `frontend/src/styles/`: plain CSS, one file for each kind of page, joined by `frontend/src/index.css`, except `frontend/src/styles/map.css`, which comes with `frontend/src/components/CountyMap.jsx`, and `frontend/src/styles/parts.css`, which comes with `frontend/src/pages/PartsPage.jsx`. `frontend/src/styles/values.css` has the colors, sizes and corners.
- `frontend/vite.config.js`, `frontend/vercel.json`, `frontend/index.html`, `frontend/package.json`, `frontend/.oxlintrc.json`, and the `frontend/.env.*` files: build, hosting and lint. Each env file sets `VITE_API_URL` and `VITE_TURNSTILE_SITE_KEY`.
- `frontend/src/testdata/`: fakeApi.js, fakeTurnstile.js, plan.js, question.js, axe.js, setup.js, and the saved API answers.

## How it connects

- The frontend only talks to the Flask API, through `frontend/src/api/client.js`, at `VITE_API_URL`. Which env file each command uses: [Running it](../../frontend/README.md#running-it).
- Endpoint paths and response keys are copied by hand from `server/`. A change in `server/` breaks the frontend only at run time, unless a test with a saved answer catches it.
- Private pages: `App` shows them only with an account, otherwise `ToLogin`. The same list is in `frontend/vercel.json` as rewrites, and in `PRIVATE_PATHS`.
- The build reads `frontend/src/pages.js`, `frontend/src/pageWords.js`, `frontend/src/example/county.js`, `frontend/src/logo.js`, `frontend/src/api/paths.js` and `frontend/vercel.json`. So these files may not import JSX or Vite-only code.
- The build: `frontend/vite.config.js` has two plugins of its own, besides `react()`. `pageFiles` (build only) writes the page files described in [Page files](../../frontend/README.md#page-files), and puts the API address into every file, as a preload of `FORM_PATH`, so a build with the live API names the live API there. `likeVercel` (preview only) imitates Vercel's 404 and the private-page rewrites, with the headers.
- `frontend/vercel.json` has `cleanUrls`, one rewrite for each private path, and the headers. Its Content-Security-Policy names the live API, the street tiles host and Cloudflare. In `vite preview` the live API's name in the headers is replaced with that mode's API.
- The Turnstile script address is `SCRIPT_URL` in `frontend/src/components/PersonCheck.jsx`. `frontend/src/vercel.test.js` reads it to check the security policy.

## Rules it keeps

- Login: `frontend/src/api/client.js` sends the stored login with every request. When the API answers 401 and the request carried the stored login (the same token is still stored), `send()` calls `setAccount(null, { ended: true })`. A 401 on a request without a login, or after a newer login, forgets nothing, so a wrong password on the form only shows its reason. `App` then shows `ENDED_MSG`, and `main` is keyed by username, so every page below it mounts again and loads as a visitor. This matters because an ended login makes even open routes answer 401.
- `getAccount()` re-reads the storage when its text changed, and returns the same object until then (React needs this). With storage blocked, the login lasts until the page closes.
- `safeNext()` only lets `?next=` go to a path on this site. Anything else gives `/`.
- Dates from the API are read as UTC in `frontend/src/dates.js`. Read in local time, a New York browser shows 2027-01-11 as Sunday the 10th.
- Names in capitals from the sources are written normally only when shown (`formatName()`); stored data stays. Text someone typed (an `owner` record) is not changed: `getPlaces()` and `baseLabel()` check `owner`.
- Squares (`makeGrid()`) are the same for everyone: places with an `owner` (a person's own sites) and places over 15 km from every area do not count.
- Colors, type sizes and corners come from `frontend/src/styles/values.css`, with two copies: `GROUND` in `frontend/src/streets.js`, for the canvas, and `theme-color` in `frontend/index.html`. There's no dark mode (`frontend/index.html` says `color-scheme` light).
- The phone width is written out in `PHONE` in `frontend/src/useMedia.js` and in most CSS files, since CSS can't use a variable there. Change them together.
- `useLoad()` ignores an answer that came after a newer request, shows no data of an old `arg`, and keeps old data when a reload fails. `load` must be the same function each render.
- A page's first `h1` and lead come from the same constants that the build writes into its file (`HOME_TITLE`, `MAP_TITLE`, `SITES_FIRST`, `HOW_LEAD`, `DATA_LEAD`, ...), so nothing jumps when the script takes over. A new page imports them rather than typing its heading.
- The dev-only page `/parts` is left out of the build (`import.meta.env.DEV`).

## Tests

- Vitest with jsdom (`npm test`, one file: `npx vitest run src/dates.test.js`). Test files sit next to the code. Set-up and stand-ins for what jsdom lacks (`showModal`, `close`, `matchMedia`, `scrollTo`, `scrollIntoView`) are in `frontend/src/testdata/setup.js`.
- `fakeApi()` in `frontend/src/testdata/fakeApi.js` swaps `fetch` for answers by `'METHOD /path'`; an unknown request gets a 404 with a message. The saved answers are described in [Tests](../../frontend/README.md#tests). Expected values come from them, from `data/bkup/demo.json`, or from backend files.
- Tests run with `TZ` set to America/New_York (`test.env` in `frontend/vite.config.js`), since CI runs in UTC where a date mistake wouldn't show. `frontend/src/dates.test.js` checks that this is set.
- `frontend/src/limits.test.js` reads `campaigns/query.py`, `mobile_units/query.py`, `vaccination_sites/query.py`, `candidate_sites/query.py`, `security/accounts.py`, `ARCHITECTURE.md` and `candidate_sites/README.md`, to keep `frontend/src/limits.js` equal to the backend.
- `frontend/src/example/example.test.js` checks that `plan.demo` in `frontend/src/example/plan.json` equals `data/bkup/demo.json`, that the route fits the plan, and that its `areas` and `grid` match the saved county answers.
- `frontend/src/vercel.test.js`: each page has a file or a rewrite, no rewrite catches everything, titles and descriptions are unique, and the policy lets in only the streets host, Cloudflare and the API in `frontend/.env.production`.
- `frontend/src/styles/values.test.js`: color contrast of the pairs in `frontend/src/styles/values.css` (4.5 for text, 3 for shapes).
- `frontend/src/App.test.jsx`: routes, redirects, focus, the picked county, and the ended login. `frontend/src/api/client.test.js`: headers, bodies, reasons, and that only a 401 with the stored login ends it, including a late 401 of an old login.

## Traps

- CI doesn't run `npm run build`, so a broken build shows only on Vercel. `pageFiles()` fails if `frontend/index.html` loses its empty root div, if no Public Sans font file is in the bundle, or if a `chunk` named in `WORDS` no longer exists, for example after a page is renamed. Run `npm run build` after such a change.
- A rewrite that catches every address stops the real 404 (`frontend/src/vercel.test.js` catches this).
- A new private page needs its `PRIVATE_PATHS` entry, a rewrite in `frontend/vercel.json`, and an entry in `privatePages` in `frontend/src/App.jsx`. A new public page needs its `WORDS` entry, or `frontend/src/vercel.test.js` fails.
- A new outside host (images, scripts, API) needs its place in the policy in `frontend/vercel.json`, and the test. Changing the API's address means changing `frontend/.env.production`, `frontend/.env.development` and the policy in `frontend/vercel.json`.
- A build with `npm run build` uses the live API and writes its address into every page file.
- Copies of backend names with no test: the paths and keys in `frontend/src/api/client.js`, `STATE` there, `MAX_DAYS_APART` in `frontend/src/dates.js`, `WEEK` in `frontend/src/form.js`, `UNIT_IDS` in `frontend/src/units.js`, and `STEPS` in `frontend/src/components/StatusScale.jsx`. A rename on the backend fails silently. Only `frontend/src/limits.js` is tested.
- `frontend/src/marks.js` changes Leaflet for all layers (it removes focus listeners on layers so a map doesn't have hundreds of tab stops).
- `frontend/src/example/` is a copy. A change to `data/bkup/demo.json` means saving `frontend/src/example/plan.json` and `frontend/src/example/route.json` again.
- Logo colors are in `frontend/src/styles/values.css` (`--road`, `--clinic`), in `frontend/public/favicon.svg` and in `docs/images/logo.svg`, by hand. `frontend/public/favicon.ico` and `frontend/public/apple-touch-icon.png` must be drawn again from the SVG.
- `frontend/src/logo.js` is drawn twice: by `frontend/src/components/Logo.jsx` and by the build in each page's first words.

## To change it

- New backend field or endpoint: add a function in `frontend/src/api/client.js`, a saved answer in `frontend/src/testdata/` if tests need it, and a test.
- New page: `frontend/src/pages.js`, `frontend/src/pageWords.js` (if public), a route in `frontend/src/App.jsx`, `frontend/vercel.json` (if private), then `frontend/src/App.test.jsx`. The page file itself: see [frontend pages](frontend-pages.md).
- New backend limit shown to people: `frontend/src/limits.js` and a line in `frontend/src/limits.test.js`.
- New color or size: `frontend/src/styles/values.css`, and a pair in `frontend/src/styles/values.test.js` if text or a shape sits on a color.
- A new format of text goes in `frontend/src/format.js` with a case in `frontend/src/format.test.js`.
