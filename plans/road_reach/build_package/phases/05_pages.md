# Phase 5: What people see

The words, the map, the radius box, the saved answers, and the sample and the example, all by road.

**Read first:** [frontend_changes.md](../../frontend_changes.md), all of it, the wiki's pages of the
[frontend](../../../../wiki/packages/frontend.md) and its [pages](../../../../wiki/packages/frontend-pages.md), and
"The example plan" in `frontend/README.md`.

## Tasks

- **T5.1 The words.** Each row of "Words" in frontend_changes.md, in the file that shows it. A test that names one of
  these sentences takes it from the file that exports it, or writes it out, as the tests around it do. The row of the
  roads on the page "Data and limits" comes with what its test compares it with: the line of the roads in `README.md`,
  with the number of road km, and the roads' source, address and date in `roads/README.md`, which the test then reads
  too. Phase 8 only checks those two again. The rows of a route and of privacy, "Adding a site", and the Data page's
  sentences about routes and sites you add are phase 6's. Until then, that page says that those are straight lines.
- **T5.2 The map and the form.** The circle around a picked place goes, with its test and its style. `MAX_ROAD_KM`
  goes into `frontend/src/limits.js`, checked by `frontend/src/limits.test.js` against its line in
  `access/validation.py`, as the other copies there are, and `MOST_KM` in `frontend/src/pages/MapPage.jsx` gives way
  to it. A number box of `FieldsForm.jsx` gets its highest value from the field's `high_value`, as it gets its lowest
  from `low_value`, with a test that the campaign form's radius takes 25 and refuses 26.
- **T5.3 The details.** The details of an area say the nearest site's road km, and, when the API answers `null`, that
  none is within `MAX_ROAD_KM` of `frontend/src/limits.js` by road.
- **T5.4 The saved answers.** Saved again from the run's own API, with `api.sh`, `NY` on and its road km loaded: the
  files that "Saved answers" in frontend_changes.md names, none of which needs an account. The answers of plans stay.
- **T5.5 The sample and the example.** In the run's database, with the account `planner` made as `pilot.py` makes it:
  1. `py.sh -m deployments.demo load -- planner`, which is what `make load_demo OWNER=planner` runs.
  2. Delete the scenario that came with it, with `delete_deployment()` of `deployments/query.py` and its ID from
     `data/bkup/demo.json`. The API can't delete a scenario, and `demo save` would refuse its sites, which aren't in
     this database.
  3. Optimize the sample through the API, and run its scenario with 500 doses.
  4. `py.sh -m deployments.demo save -- planner`, as
     [frontend_changes.md](../../frontend_changes.md#the-sample-and-the-example) says.
  5. Save the example's answers again, `frontend/src/example/plan.json` and `route.json`, from the same database.
  6. `frontend/src/pages/HomePage.test.jsx` types numbers of today's sample, such as 45,007 and 32,422: it takes them
     from `frontend/src/example/example.js` instead, as `ExamplePage.test.jsx` does.

  Keep the account until T5.6 is done, then delete it and what it has.
- **T5.6 The pages.** S7 for: Home, the map of Broome with an area picked, Results of the sample, Data and limits,
  How it works. For Results, log the browser in as `planner`, since an account made this way has no password to type:
  in the page's local storage, under the key `ACCOUNT_KEY` of `frontend/src/account.js`, put the JSON of a login
  answer, with the fields `USERNAME` and `TOKEN` of `security/accounts.py`, the token from its `make_login()`. That's
  what `setAccount()` keeps after a real login.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C5.1 | The site | S2 |
| C5.2 | The example | `frontend/src/example/example.test.js` passes, and `data/bkup/demo.json` has one campaign with its results and one scenario, of 500 doses |
| C5.3 | No straight line left by mistake | `git grep -n "straight line"` in `frontend/src`: every hit that's about a distance is about a route or about a site of a person's own |
| C5.4 | The pages (once) | S7: a picture of each page of T5.6 at 390 and 1440 px, each with "by road" where frontend_changes.md says, and the details of the picked area with its road km |
| C5.5 | Tests | S1 |
| C5.6 | Independent review (once) | S4, also of the words: plain English, short sentences, no em dashes, no names, and nothing about a class, a team or how the text was written |
| C5.7 | Clean | S6 |

## Rounds

At least 3.

- **Round 1: It works.** T5.1 to T5.6. Checks C5.1 to C5.5.
- **Round 2: It holds (independent).** S4. Checks C5.1 to C5.3, C5.5 to C5.7.
- **Round 3: It looks right.** S7 again, after the last change of the phase, with the sample loaded and optimized again
  as in T5.5 if it's gone. Checks C5.1 and C5.4.

## Commits

`Say by road on the pages`, `Drop the circle that showed a straight line`, `Save the sample and the answers again by
road`.
