---
sources: server/, wsgi.py, local.sh
checked: 377cb41
---

# Server: the API package

`server/` is the Flask-RESTX app. It turns requests into calls to the packages' query.py modules, and turns what they raise or return into status codes. It holds no rules about sites, units or campaigns, which live in each package, or about who may do what, which lives in `security/security.py`. The endpoints are listed in [API](../../README.md#api), the rules every route keeps in [API](../../ARCHITECTURE.md#api), and a request's whole path in [request flow](../flows/request.md).

## Files

- `server/endpoints.py`: creates `app` and `api`, sets CORS and the body limit, adds the six namespaces, and has `/hello` and `/endpoints`. `wsgi.py` imports `app` from here for Vercel, and `local.sh` runs `server.endpoints` with Flask.
- `server/shared.py`: what the endpoint files share. `needs()`, `check_item()`, `current_account()`, `json_object()`, `is_readable()`, `county_arg()`, `changes_model()`, and the limits and messages (`MAX_BODY_BYTES`, `MAX_LEVELS`, `NO_LOGIN`, `BAD_LOGIN`, `LOADED`, `NOT_JSON`, `TOO_BIG`).
- One RESTX namespace per file, all at the path `/`:
  - `server/account_endpoints.py`: `/signup`, `/login`.
  - `server/site_endpoints.py`: `/vaccination-sites` and `/candidate-sites`, the models `point_model` and `hours_model`, and the steps both kinds share: `get_site()`, `add_site()`, `update_site()`, `delete_site()`, each given the kind's query module.
  - `server/mobile_unit_endpoints.py`: `/mobile-units`, and `unit_model`.
  - `server/area_endpoints.py`: `/states`, a state's counties, `/areas`, `/access/underserved`, an area's access and nearest site, and a candidate site's coverage. It checks `county` and `radius` (`county_arg()`, `radius_arg()`).
  - `server/campaign_endpoints.py`: campaigns, the form, and `/campaigns/<campaign_id>/<action>`. Also `version_of()`, `check_version()`, `get_campaign_to_change()`, `try_change()`, `as_shown()`.
  - `server/deployment_endpoints.py`: optimize, results, simulate, scenarios, and a deployment's route.

## How it connects

- Calls each package's query.py, `security/security.py` (`needs_login()`, `is_permitted()`), `security/accounts.py` (`read_login()`, `sign_up()`, `log_in()`), `campaigns/lifecycle.py`, `campaigns/form.py`, `deployments/optimize.py`, `deployments/route.py`, and `access/` for the access reports. From `security/captcha.py` it uses only `UnavailableError` and its message: `sign_up()` asks Cloudflare.
- It never talks to MongoDB itself. It does make one write by reading: see the signing key under Traps.
- Most models use the packages' field-name constants, so a renamed field changes the docs too. The access reports in `server/area_endpoints.py` and the optimizer's metrics in `server/deployment_endpoints.py` type their field names: rename those in both places.

## Rules it keeps

- The order of answers: 401 first, before anything else is read. Then 404 for an item that's missing or not yours, and 403 for a loaded site. On a campaign's edit, delete, action or optimize, a stale `?version=` gives 409 next. Then the body: 413 or 400. A 409 can still follow, if the campaign's status doesn't allow the change or it changed meanwhile, so a Deployed campaign sent a bad body gets 400, not 409. The coverage and area access reports check `radius` (400) before they look up the item.
- `needs()` gives a 401 when the route needs an account and there's no login, and on any route that has it when the login sent is not valid. The routes in `OPEN_ROUTES` in `server/tests/test_permissions.py` have no `needs()` and never read the header.
- `check_item()` reads the feature and action from `g.needs`, which `needs()` sets, so it works only in a method decorated with `needs()`. It answers 404 with the same words for an item that doesn't exist and for someone else's. `LOADED` (403) comes only when the caller may read the item but not do the action. `RESTX_ERROR_404_HELP` is off in `server/endpoints.py`, so flask-restx adds no route hints to a 404. `DeploymentRoute.get()` checks a deployment through its campaign.
- A `ValueError` from a package becomes a 400 with its words, and `None` or `False` from a query a 404. `ConflictError` becomes 409 (`try_change()`). Account errors: `TakenError` 409, `WrongPasswordError` 401, `LockedError` 429, `UnavailableError` 503.
- Bodies: `json_object()` turns Flask's errors into 413 `TOO_BIG` (the limit is `MAX_CONTENT_LENGTH`, set to `MAX_BODY_BYTES`) and 400 `NOT_JSON`, refuses NaN, Infinity, a field name starting with `$` and more than `MAX_LEVELS` levels, and answers 400 `NOT_AN_OBJECT` for anything but an object. A body without the JSON content type gets Werkzeug's own 415, which `json_object()` lets through. A value MongoDB can't hold becomes a `ValueError` in `data/db_connect.py`, so a 400.
- An edit (PUT) takes only the fields to change: `changes_model()` copies the add model with nothing required and no defaults.
- `optimize` is in `ALL_ACTIONS`, so `as_shown()` lists it, but not in `PUBLIC_ACTIONS`. A POST to `/campaigns/<id>/optimize` reaches the route in `server/deployment_endpoints.py`, since Werkzeug prefers a fixed path segment. The `PUBLIC_ACTIONS` check and `apply_action()` refusing `optimize` are backstops.
- CORS: the browser may keep the answer for `ASK_AGAIN`, two hours.

## Tests

The tests use the test database. See [testing](../testing.md).

- `server/tests/test_permissions.py`: `ROUTES` (each route's feature and action) and `OPEN_ROUTES`. `test_every_route_is_listed_above` compares them with the app's routes. Other tests check 401, 403 and 404, and that someone else's item looks like a missing one, for every route with an id, against the table read by `read_table()` in `security/tests/architecture.py`. `test_a_visitor_has_to_log_in` counts the routes a visitor can't use, so a new one changes that number. It also checks CORS, and that Swagger's `security` matches `needs_login()`.
- `server/tests/test_swagger.py`: every route documented, every answer and parameter described, and every PUT model the same as its POST model with nothing required. `test_swagger_describes_the_fields_a_site_takes` in `server/tests/test_sites.py`, `test_swagger_describes_a_unit` in `server/tests/test_mobile_units.py` and `test_swagger_describes_a_campaign` in `server/tests/test_campaigns.py` compare each model's fields and `required` with the query.py `FIELDS`, but not limits such as `min` or `max_length`.
- `server/tests/test_campaigns.py`, `server/tests/test_deployments.py`, `server/tests/test_sites.py`, `server/tests/test_mobile_units.py`, `server/tests/test_access.py`, `server/tests/test_accounts.py`, `server/tests/test_owners.py`, `server/tests/test_endpoints.py`: each route's own behavior. Error texts come from the constants, or from calling the query function. `server/tests/test_sites.py` has the bodies that can't be read or stored. It stores only the sites of the states that are on, since listing every county of the country takes too long, and adds Nevada's areas for a site in Clark County, which is wider than `MAX_KM_FROM_COUNTY`. `test_every_action_there_is` ties `ALL_ACTIONS` and `PUBLIC_ACTIONS` to `STATE_TABLE`.
- `server/tests/conftest.py`: `endpoints_use_test_db` sends every database name to the test database, and `read_raw()` reads a loader's sites of `TEST_STATES` once. `log_in` makes real logins. `logged_in` sets a module's `TEST_CLIENT` to a user.

## Traps

- Any `Bearer` login, even a made-up one, sent to a route with `needs()`, reaches `read_login()`, which makes the signing key in whatever database the API uses. A test that sends one without `endpoints_use_test_db` writes to the real one. Other schemes, like Basic, get a 401 without reading anything.
- Sign-up and login don't use `needs()`. They read `json_object()` and map their own errors.
- A check that's only in query.py isn't in Swagger, and the models' `min` and the like are for the docs only. Change both.
- `TOO_BIG` and `README.md` say "1 MB" in words. Change them with `MAX_BODY_BYTES`.
- Deleting a campaign that's already gone still calls `delete_campaign()`, which removes any results left with its id, then answers 404. That's on purpose, for a delete that broke off.
- `docs = Namespace('shared')` exists only so `needs()` can add docs. It isn't added to the app.

## To change it

- A new route: add it to a namespace in the right file. Use `@needs(FEATURE, ACTION)` on any route whose answer depends on who asks, even one open to visitors, and `check_item()`, or a helper that calls it like `get_campaign()`, for any item it loads. Add `@ns.response` for each status it can give, and a model for each body and answer.
- Then add it to `ROUTES` in `server/tests/test_permissions.py`, or to `OPEN_ROUTES` if its answer is the same for everyone, and update the count in `test_a_visitor_has_to_log_in` if visitors can't use it.
- A new feature or action: add it to `security/security.py` and the table in [Permissions](../../ARCHITECTURE.md#permissions), which a test compares. `needs_login()` raises `KeyError` for an unknown pair.
- A new item with an edit route: build its PUT model with `changes_model()` from the POST model.
- A new lifecycle action: `STATE_TABLE` and `PUBLIC_ACTIONS`. One that must save something with it needs its own route, as `optimize` has, and `test_every_action_there_is` changed.
