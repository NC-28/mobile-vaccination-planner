---
sources: frontend/src/api/, frontend/src/account.js, frontend/src/useLoad.js, frontend/src/App.jsx, frontend/src/components/LoadError.jsx, frontend/src/components/FieldsForm.jsx, server/shared.py, server/endpoints.py, server/tests/test_permissions.py, security/security.py, security/owners.py, security/accounts.py, data/db_connect.py
checked: e8827bd
---

# A request, from a page to MongoDB and back

This happens every time a page reads or changes something. It ends with the page showing the answer, or the API's reason for refusing. The status codes are listed in [API](../../README.md#api) in the README, and the rules behind them in [API](../../ARCHITECTURE.md#api) in ARCHITECTURE.md.

## Steps

1. A page reads with `useLoad(load, arg)` (`frontend/src/useLoad.js`), or changes something with a write helper. Both call a function of `frontend/src/api/client.js`, such as `getCampaigns()` or `updateCampaign()`.
2. `send(method, path, body)` in `frontend/src/api/client.js` is the only `fetch` in the app. It sends JSON to `API_URL`, and adds `Authorization` with `Bearer` and the token if `getAccount()` in `frontend/src/account.js` has a login.
3. Flask, set up in `server/endpoints.py`, answers the browser's CORS question, and Flask-RESTX picks the route in one of the endpoint files of `server/`.
4. The route's `needs(feature, action)` (`server/shared.py`) runs first. `current_account()` reads the header once per request. A header that isn't a valid login gets a 401 at once, even where visitors may read, such as the lists of sites. No header on a route that needs an account gets a 401 too. For a `Bearer` login, `read_login()` in `security/accounts.py` checks the signature, the age and the account. It reads the signing key, and makes it if the database has none. The routes in `OPEN_ROUTES` in `server/tests/test_permissions.py`, such as `/hello`, `/states`, `/campaigns/form`, `/signup` and `/login`, have no `needs()` and never read the header.
5. A route for one item reads it through its package's query.py and hands it to `check_item(item, missing)`. That asks `is_permitted()` in `security/security.py` whether this account may read it, then whether it may do the action. A list that needs a county reads `?county=` with `county_arg()`.
6. A route with a body reads it with `json_object()` (`server/shared.py`). Only then does Flask's `MAX_CONTENT_LENGTH` apply, so a body over 1 MB gets its 413 after the login and the item have passed.
7. The package's query.py checks the data, and raises `ValueError` with the reason if it's wrong. For what people add, `add()`, `owned_by()` and `seen_by()` in `security/owners.py` put in the owner and filter by it. Only `data/db_connect.py` then talks to MongoDB.
8. The route returns a dict, which Flask-RESTX sends as JSON with 200, 201 or 204.
9. Back in `send()`: no answer at all throws `NO_ANSWER_MSG`. A 401 for a login that's still the stored one calls `setAccount(null, { ended: true })`. Then any refusal throws an `Error` with the API's `message`, or `NO_REASON_MSG` and the status if the answer isn't JSON. A 204 gives `null`.
10. `useLoad()` keeps the data or the error, and drops an answer that came after a newer request. The page shows a waiting line, a `LoadError` with "Try again", or the data. A form shows the error under itself and keeps what was typed.

## What can go wrong

| What | Where it's caught | Status and message |
| --- | --- | --- |
| The API can't be reached | `send()` | no status: `NO_ANSWER_MSG` |
| No login, on a route that needs one | `needs()` | 401, `NO_LOGIN` |
| A login that ended, was changed, or whose account is gone | `current_account()` | 401, `BAD_LOGIN`. The browser forgets the login, `frontend/src/App.jsx` shows `ENDED_MSG`, every page loads again as a visitor's, and a private page sends the person to log in |
| A list without `?county=` | `county_arg()` | 400, `NO_COUNTY` |
| An item that doesn't exist, or someone else's | `check_item()` | 404, with the same text for both |
| A change to a loaded site | `check_item()` | 403, `LOADED` |
| A body that isn't JSON, is too deep, or has NaN or a field name with `$` | `json_object()` | 400, `NOT_JSON` |
| A body that isn't an object | `json_object()` | 400, `NOT_AN_OBJECT` |
| A body over 1 MB | Flask, through `json_object()` | 413, `TOO_BIG` |
| A body without the JSON content type | Werkzeug, which `json_object()` lets through | 415, Werkzeug's own text |
| A value that's wrong, or that MongoDB can't hold | the package's query.py, `check_storable` | 400, the reason |
| A campaign that changed, or whose status doesn't allow it | `campaigns/query.py`, `campaigns/lifecycle.py` | 409, the reason. See [plan flow](plan.md) |
| An answer that isn't JSON, such as a host's error page | `send()` | `NO_REASON_MSG` and the status |

## What's saved, and what's worked out on each request

- There are no sessions. Only a login try writes something, its count of wrong passwords, and the first `Bearer` login can make the signing key. The browser keeps the login in its storage under `ACCOUNT_KEY`, and other tabs follow it.
- Worked out on each request: who sends it, what they may do, a campaign's `version` and its `actions`, and every route.
- The browser remembers the answer to the CORS question for `ASK_AGAIN` (two hours), so a request with a login doesn't take two.
