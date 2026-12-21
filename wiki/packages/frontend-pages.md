---
sources: frontend/src/pages/, frontend/src/components/
checked: 17df776
---

# Frontend pages and parts

The pages of the React app and the parts they share. What holds them together (routes, the API client, the login, the build) is on [frontend](frontend.md). [Pages](../../frontend/README.md#pages) in the frontend README lists the addresses.

## Files

Public pages, which anyone can open (all routes are in `frontend/src/App.jsx`, the addresses and titles in `frontend/src/pages.js`):

- Home: `frontend/src/pages/HomePage.jsx`, with `frontend/src/components/ExampleMap.jsx` and `frontend/src/components/KeyMap.jsx` (loaded late, once the counties are there). A visitor starts here. Someone with a login is redirected to Campaigns.
- Map: `frontend/src/pages/MapPage.jsx` (it reads `?radius=` and `?campaign=`; `frontend/src/App.jsx` handles `?county=`) around `frontend/src/components/AccessMap.jsx`. Its parts: `frontend/src/components/CountyMap.jsx`, `frontend/src/components/DotDetails.jsx`, `frontend/src/components/Legend.jsx`, `frontend/src/components/AreasTable.jsx`, `frontend/src/components/MapFrame.jsx`, `frontend/src/components/MapButtons.jsx`.
- Sites: `frontend/src/pages/SitesPage.jsx`. A visitor reads. A login adds the forms and the Edit and Delete buttons on the person's own rows.
- Log in and Sign up: no page file. `frontend/src/components/AccountForm.jsx` is both, by `mode`. Sign up also has `frontend/src/components/PersonCheck.jsx`.
- Text pages, each loaded only when opened: `frontend/src/pages/HowPage.jsx`, `frontend/src/pages/DataPage.jsx`, `frontend/src/pages/PrivacyPage.jsx`, `frontend/src/pages/AccessibilityPage.jsx`, and Example (`frontend/src/pages/ExamplePage.jsx`, which uses `frontend/src/components/RouteView.jsx` and `RunAnswer` from `frontend/src/components/RunDetails.jsx`). Not found: `frontend/src/pages/NotFoundPage.jsx`.

Pages that need a login (`PRIVATE_PATHS` in `frontend/src/pages.js`):

- Campaigns: `frontend/src/pages/CampaignsPage.jsx`. `CampaignsTable()` is the list, `FirstSteps()` the guide for a new account.
- Results: `frontend/src/pages/ResultsPage.jsx`, with `frontend/src/components/RunDetails.jsx` (one run: answer, map, route, chosen sites, the scenario form), `frontend/src/components/RunsTable.jsx` (compare runs), `frontend/src/components/SelectedSitesTable.jsx`.
- Route sheets (printable): `frontend/src/pages/SheetsPage.jsx`, with `RouteSheet()`. The page's file is loaded only when opened.
- Mobile units: `frontend/src/pages/UnitsPage.jsx`.
- Account: `frontend/src/pages/AccountPage.jsx` (only the login's own facts and Log out; it loads late).

Shared parts, by group:

- Forms: `frontend/src/components/FieldsForm.jsx` (`FieldsForm()`), `frontend/src/components/Field.jsx`, `frontend/src/components/PointPicker.jsx` (a map to set a place, an `onPoint` use of `CountyMap`). `frontend/src/components/CampaignHints.jsx` shows what limits a plan while the form is typed.
- Lists you can change: `frontend/src/components/Records.jsx` (`Records()`: table, search via `frontend/src/components/ListTools.jsx`, add, edit, delete), `frontend/src/components/Table.jsx` (`Table`, `Row`, `Cell`), `frontend/src/components/Question.jsx` (`useQuestion()`, a confirm dialog).
- Plan views: `frontend/src/components/RouteView.jsx` (`Timetable()`, `NoVisitWarning()`), `frontend/src/components/StopMap.jsx` (`useCountyMap()`, `StopMap()`), `frontend/src/components/DotMap.jsx` (a county drawn from its own dots, no Leaflet), `frontend/src/components/AccessBar.jsx`, `frontend/src/components/StatusScale.jsx`, `frontend/src/components/PlanSwitch.jsx`.
- Frame and state: `frontend/src/components/Header.jsx` (the menus, `VISITOR_MENU` and `ACCOUNT_MENU`), `frontend/src/components/Footer.jsx`, `frontend/src/components/Title.jsx`, `frontend/src/components/LoadError.jsx`, `frontend/src/components/ErrorPage.jsx`, `frontend/src/components/ApiStatus.jsx`, `frontend/src/components/Message.jsx`, `frontend/src/components/CountyPicker.jsx`, `frontend/src/components/Logo.jsx`, `frontend/src/components/Icon.jsx`.
- Design check: `frontend/src/pages/PartsPage.jsx` shows every part in each of its states. Its inputs are `frontend/src/pages/CampaignParts.jsx`, `frontend/src/pages/FormParts.jsx`, `frontend/src/pages/ListParts.jsx`, `frontend/src/pages/MapParts.jsx` and `frontend/src/pages/TextParts.jsx`, which use saved API answers from `frontend/src/testdata/`. `/parts` exists only with the development server (`import.meta.env.DEV`), so the build leaves it out.

## How it connects

- Routing: `frontend/src/App.jsx` picks the page. A visitor on a private address is sent to `/login?next=<address>` (`ToLogin()`), and after logging in goes to `next` through `safeNext()` (`frontend/src/next.js`). A login on Log in or Sign up goes to `next` too.
- `frontend/src/App.jsx` owns what pages share: the campaign form (`getForm`), the picked county (`DEFAULT_COUNTY`, kept across pages, written to `?county=` only on the map), and `<main key=username>`, so another account starts with nothing of the last one.
- Lazy loading: `lazyPage()` and `preloadPage()` in `frontend/src/App.jsx` load the late pages. Leaflet is loaded only when a map with `CountyMap` shows (`React.lazy` in `frontend/src/components/AccessMap.jsx` and `frontend/src/components/PointPicker.jsx`).
- Every page reads the API through helpers of `frontend/src/api/client.js` and the hook `useLoad()` (`frontend/src/useLoad.js`), which gives `{data, error, loading, reload}`. Writes go through the same module: `addCampaign`, `updateCampaign`, `runAction`, `deleteCampaign`, `simulate`, and the generic `addRecord`, `updateRecord`, `deleteRecord` that `Records()` uses for sites and units. No component calls `fetch`.
- Which pages call which helpers: Map and `AccessMap()` use `getAreas`, `getSites`, `getCandidateSites`, and (logged in) `getCampaigns` and `getCampaign`. Campaigns: `getCampaigns`, `getUnits`, the write helpers above, and `getUnderserved` in `CampaignHints`. Results: `getResults`, `getUnits`, `simulate`, `getRoute` inside `RunDetails()`, and `getAreas` and `getSites` through `useCountyMap()`. Sheets: `getCampaign`, `getRoute`, `getCounties`, `getCandidateSites`, `getAreas` and `getSites` through `useCountyMap()`, and `getAllSites` through `useBaseLabel()`. Units: `getUnits`, `getCounties`, `getPlaces`, and `getAllSites` through `useBaseLabel()`. Account: `getCampaigns`, `getUnits`. Home: `getCounties`. Sites: `getSites` or `getCandidateSites` through `Records()`. App: `getForm`, and `getHello` through `ApiStatus`.
- `Records()` takes either `load` and `arg` (Sites) or `records` from the page's own `useLoad()` (Units, which also needs the list for base labels). Its `fixed` adds fields a new record has but the form doesn't show, such as `county_fips` and `state_fips` for a site.
- Home and Example show the sample campaign saved in `frontend/src/example/` and need no API or account. See [The example plan](../../frontend/README.md#the-example-plan).
- The private pages never see another account's data: the API filters by login. The frontend only decides what to show (`record.owner === account.username` for the buttons in `Records()`).

## Rules it keeps

- Loading, errors, empty lists: a page shows a `waiting` paragraph while `useLoad()` has no data, a `LoadError` with a "Try again" button when it fails, and the old data stays if only a reload fails. A page that depends on a part still works without it: the Results page shows without the units, the sheets without the areas, the campaign list without the units.
- The API's own reason is shown: `FieldsForm()` shows the error message of `send()` in `frontend/src/api/client.js` under the form and keeps what was typed. Only simple limits (required, number range, length, a day ticked) are checked in the browser, through the boxes' custom validity, plus what a form passes as `check`: the campaign and scenario forms pass `checkDays()` from `frontend/src/dates.js`, which refuses a last day before the first and a campaign longer than `MAX_DAYS_APART`. Rules the page can't know come from the API.
- An ended login: the page of the last account goes away, and a private address redirects to Log in. How: the Login rule on [frontend](frontend.md).
- A crash in a page shows `BrokenPage` (`frontend/src/components/ErrorPage.jsx`, keyed by the address). A map that can't load shows a notice and the list still works (`AccessMap()` and `PointPicker()` wrap their map in `ErrorPage`). `ApiStatus` shows a notice when the server can't be reached.
- One form component builds every form from a description of fields in the format of `frontend/src/form.js` (`input_type`, `choices`, `typecast`, `low_value`, and so on). The campaign form is `GET /campaigns/form` (`getForm()`). Sites, units, log in and sign up use descriptions written in their own files, in the same format. The map's radius box uses the `radius_km` field of the campaign form.
- A page's `h1` and lead come from `frontend/src/pages.js` and `frontend/src/pageWords.js` (`MAP_TITLE`, `SITES_FIRST`, `HOW_LEAD`, ...), the words the build already put in the page's own file. A page that types its own heading makes the first words jump when the script takes over.
- Login boxes carry `autocomplete` (`username`, `current-password`, `new-password`) so a browser can save and fill them in (`frontend/src/components/AccountForm.jsx`). Its name and password limits repeat `security/accounts.py`, except the longest password, which the form leaves unchecked on purpose.
- Forms and lists change one thing at a time: `Records()` and `CampaignsPage()` turn every button off while a change is sent, while the list is out of date or failed to load, and while one record is being edited. After a change the list is read again, even if it failed.
- Titles: `Title()` sets the tab to `<title> | Reach` for an `h1`. Only the home title (`HOME.title`) leaves out the ` | Reach`. A page that is still loading gets its focus on `<main>`, then `Title()` takes it.
- Leaflet is used directly, not through a React wrapper. It's imported only by `frontend/src/components/CountyMap.jsx` and `frontend/src/marks.js` (`GrayStreets`, `Square`), which only CountyMap imports. It draws OpenStreetMap streets in gray, and the map works without them.
- `CountyMap` keeps the Leaflet map in refs, and moves only when `place` changes (`shownPlace`). When only `dots` change, it redraws them where it is. A caller passes a new `place` to move the map, and memoizes `dots`, as `AccessMap()` does, to avoid redraws.
- A dot is a plain object: `key`, `kind`, `location`, `radius` or `number`, and `label`. `kind` picks its CSS rules and whether it's a circle or a square (`PLACES` in `frontend/src/components/CountyMap.jsx`). A new kind needs CSS in `frontend/src/styles/map.css` and an entry in `frontend/src/components/Legend.jsx`.
- GeoJSON has longitude first and Leaflet latitude first, so `latLng()` in `frontend/src/components/CountyMap.jsx` flips every point, and `PointPicker()` flips its bounds. A press on a point map hands back `[lon, lat]` again.
- `zoomAnimation` stays `false`: Leaflet 1.9 fails if the map closes during a zoom animation.
- A map is described by words too: each map has a name and description for screen readers, the dots are hidden from them, and the same areas are in a table.
- `frontend/src/components/RouteView.jsx` says "up to" in `NoVisitWarning()`: a chosen site with no visit still counts in the coverage, but another site may reach the same people, so their number is a limit. Unassigned sites are listed with their reason.
- `frontend/src/components/CampaignHints.jsx` only informs. For a county where nobody lives beyond the radius it says everyone has a site in reach and a campaign would add no access: an empty plan is a normal result in some counties.
- `SOURCES` in `frontend/src/pages/DataPage.jsx` is typed in (counts, dates, names). Each row's `from` is a list of sources, each with its link: the pharmacies, schools and colleges have two. Its test checks them against `README.md` and the data READMEs.

## Tests

- Most pages and many parts have a .test.jsx next to the file (all in `frontend/src/pages/` and `frontend/src/components/`). They never call the API: `fakeApi()` from `frontend/src/testdata/fakeApi.js` answers with real API answers saved in `frontend/src/testdata/`. Expected values come from those files, from the exports of the files under test (messages), or are written out as plain sentences.
- Pages with the most tests: `frontend/src/pages/CampaignsPage.test.jsx` (every action, one thing at a time, focus, edit, hints), `frontend/src/pages/ResultsPage.test.jsx` (runs, scenarios, route, rings), `frontend/src/pages/MapPage.test.jsx`, `frontend/src/pages/SitesPage.test.jsx`, `frontend/src/pages/UnitsPage.test.jsx`.
- `frontend/src/components/CountyMap.test.jsx` guards `zoomAnimation` ("has no zoom animation"), and cleaning up when the map closes, and the wheel zooming only with focus.
- `frontend/src/pages/DataPage.test.jsx` checks each source row against `README.md` and the READMEs of the data folders.
- axe accessibility checks (`noProblems()` in `frontend/src/testdata/axe.js`) run in the tests of Home, the text pages, Account, Campaigns, Sheets, Parts (every part), and of `FieldsForm`, `Table`, `Question`, `PointPicker` and a few more.
- Turnstile is stood in by `frontend/src/testdata/fakeTurnstile.js` (used by `frontend/src/components/AccountForm.test.jsx`).
- Run: `npm test` in `frontend/`. See [Tests](../../frontend/README.md#tests).

## Traps

- `Title()` sets `document.title` in an effect, and only for `h1`. A part that shows a heading smaller than h1 passes `as`, so it does not change the tab.
- A page's key matters: `CampaignResults` starts fresh per campaign (`key={id}` in `ResultsPage()`), `RunDetails()` per run (`key={shown?.id}`), `Records()` per kind and county (`key={kind + county}`), `FieldsForm()` for the radius per value. A change that drops a `key` leaves old text in the boxes.
- After Optimize, `CampaignsPage()` navigates to Results with the state `{ fresh: true }`. `ResultsPage()` reads it once and clears it, so a reload does not fill the map's rings in again.
- `useLoad()` needs a `load` function that is the same on every render. A new function each time loops. Pass what changes as `arg`.
- `FieldsForm()` reads `values` only when it mounts (its `start`). To show other values, give it another `key`.
- Mixed lat/lon order is the usual bug: `CountyMap` takes `dots` as GeoJSON points and flips them itself. Do not flip before passing them.
- `MapPage()` ignores `?campaign=` for a visitor and the page takes the radius from `?radius=` only if the API's range allows it (`isRadius()`, a copy of the API's limit).
- Text typed by a person is shown as it is, and names from the data files go through `formatName()`: `shown()` in `frontend/src/pages/SitesPage.jsx` decides by `site.owner`.
- Campaign field names are typed in as plain strings: `'radius_km'` and `'county_fips'` in `frontend/src/pages/MapPage.jsx` and `frontend/src/pages/ResultsPage.jsx`, and the keys of `HINTS` in `frontend/src/pages/CampaignsPage.jsx`. Renaming a field in `campaigns/query.py` breaks them only when the app runs.
- Constants are copies of the backend's in a few places, with a comment naming where: `OPTIMIZE` and `NOT_EDITABLE` (campaign lifecycle) in `frontend/src/pages/CampaignsPage.jsx`, `MAX_SCENARIOS` and `CAN_CHANGE` in `frontend/src/pages/ResultsPage.jsx`, `SITE_TYPES` in `frontend/src/pages/SitesPage.jsx`, `MOST_KM` in `frontend/src/pages/MapPage.jsx`, `COUNTY_FIELD` in `frontend/src/components/CountyPicker.jsx`, the name limits in `frontend/src/components/AccountForm.jsx`. Nothing checks them against the backend, so change both sides together.

## To change it

- A new public page: add its object to `frontend/src/pages.js` (and to `PAGES`), the file in `frontend/src/pages/`, a `Route` or `TEXT_PAGES` entry in `frontend/src/App.jsx`, a menu entry in `frontend/src/components/Header.jsx` if it is in the menu, and its `WORDS` entry in `frontend/src/pageWords.js`, from which the build writes its file. A private page needs `PRIVATE_PATHS`, `privatePages` in `App()` and a rewrite in `frontend/vercel.json`. `frontend/src/vercel.test.js` fails if a public page has no `WORDS` entry or a private one no rewrite.
- A new field in a form: describe it in the shape of `frontend/src/form.js`. For the campaign form, the field comes from the API (`campaigns/query.py`), and the page only adds a hint (`HINTS` in `frontend/src/pages/CampaignsPage.jsx`). A new kind of box needs `FieldsForm()` and `frontend/src/form.js`.
- A new campaign action or status: the buttons come from `campaign.actions` of the API, so only `QUESTIONS`, `QUIET`, `NOT_EDITABLE` in `frontend/src/pages/CampaignsPage.jsx` and the steps in `frontend/src/components/StatusScale.jsx` may need it.
- A part: also add its states to the matching file in `frontend/src/pages/` for the Parts page (CampaignParts.jsx, FormParts.jsx, ListParts.jsx, MapParts.jsx, TextParts.jsx), because `frontend/src/pages/PartsPage.test.jsx` runs axe on each.
- A count or date on the Data page: change `SOURCES` and the matching README line. The test fails if they disagree.
- Change the example plan: replace the files in `frontend/src/example/` (`frontend/src/example/example.test.js` checks them against `data/bkup/demo.json`).
