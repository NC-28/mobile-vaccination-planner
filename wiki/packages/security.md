---
sources: security/
checked: e8827bd
---

# Security

Accounts, signed logins, the sign-up check, the permission rules and item owners. The API's routes call it. It doesn't read requests: `server/shared.py` does. Why the rules are in the code, and what's left out on purpose, is in [security/security.md](../../security/security.md). The table is in [Permissions](../../ARCHITECTURE.md#permissions), and what a person can do with an account in [Accounts](../../README.md#accounts). Sign-up and login step by step: [accounts flow](../flows/accounts.md).

## Files

- `security/security.py`: the rules. `security_recs` maps each feature, then each action, to its checks (`LOGIN`, `OWNER`). `needs_login(feature, action)` and `is_permitted(feature, action, account, item=None)`. Features: `VACCINATION_SITES`, `CANDIDATE_SITES`, `CAMPAIGNS`, `MOBILE_UNITS`. `OWNER` is the field name.
- `security/accounts.py`: `sign_up()`, `log_in()`, `make_login()`, `read_login()`, and `_count_try()`, `_code()`, `_signing_key()`. Errors: `TakenError`, `WrongPasswordError`, `LockedError`. The limits and messages are constants at the top.
- `security/captcha.py`: `check(proof)` asks Cloudflare Turnstile. `UnavailableError` means it can't tell.
- `security/owners.py`: `owned_by(owner)` and `seen_by(owner)` make MongoDB filters. `add(collection, doc, owner, limit)` stores an item with its owner and enforces the account's limit.
- `security/tests/architecture.py` reads the table from `ARCHITECTURE.md`, and `security/tests/conftest.py` fakes Cloudflare.

## How it connects

- `server/account_endpoints.py` calls `sign_up()` and `log_in()`. `server/shared.py` calls `read_login()` from `current_account()`, `needs_login()` from `needs()`, and `is_permitted()` from `check_item()`.
- The query.py of `vaccination_sites/`, `candidate_sites/`, `mobile_units/` and `campaigns/` use `add()`, `owned_by()` and `seen_by()`. The two site loaders and `deployments/demo.py` use `owned_by()` too.
- It uses `data/db_connect.py`, Werkzeug's password hashes, itsdangerous for signing, and Python's urllib for Turnstile: nothing Flask doesn't already bring.
- MongoDB: `accounts` (the username in small letters as `_id`, `password_hash`, `wrong_passwords`, `locked_until`) and `secrets` (one document, the signing key). It writes `owner` into the items of the other packages.
- `TURNSTILE_SECRET` is read on each sign-up. See [operations](../operations.md).
- `frontend/src/limits.js` copies `LOGIN_SECONDS` (as days), `MAX_OWN_SITES`, `MAX_UNITS` and `MAX_CAMPAIGNS`. `frontend/src/limits.test.js` reads each Python line with a pattern, so keep them one line each, a number or a product like `7 * 24 * 60 * 60`.

## Rules it keeps

- A username is 3 to 30 ASCII letters, digits, dots, dashes or underscores (`USERNAME_PATTERN`), stored in small letters as the `_id`, so names that differ only in capitals are one account. A password has `MIN_PASSWORD` to `MAX_PASSWORD` characters, and is stored only as a hash.
- A login is a signed token (itsdangerous, SHA-384) that works for `LOGIN_SECONDS`. It holds the username and `_code()`, 16 characters of a SHA-256 of the password hash. So a deleted account's logins end, even if someone takes its name again.
- The signing key is made the first time it's needed and kept in `secrets`. It's read on every login check, so deleting it ends every login at once. Two requests making it at once both use the one MongoDB kept. Every request with a login costs two reads: the key and the account.
- `_count_try()` counts a try as wrong before the password is checked, with an update that matches only if nobody counted since it was read. The `MAX_WRONG`th wrong try in a row locks the account for `LOCK_SECONDS`. So many guesses at once can't pass the limit, and a locked account costs no hashing. A right password sets the count back to 0. An unknown username stores nothing and gets the same `WrongPasswordError`, though sooner, which is accepted since sign-up says which names are taken.
- Sign-up checks the username, the password and whether the name is taken, then the proof last, since a proof works only once. A proof that isn't text of at most `MAX_PROOF` characters is refused before Cloudflare is asked.
- Only a clear yes from Cloudflare counts. A proof Cloudflare calls bad (`BAD_PROOF`) is a `ValueError`, so a 400. A missing, blank or wrong `TURNSTILE_SECRET`, or no clear answer, is `UnavailableError`, so a 503. The secret is stripped, since a .env written on Windows ends values with a carriage return. Secrets, passwords and proofs are never printed.
- An unknown feature or action raises `KeyError`, so a typo can't open anything.
- `is_permitted()` on an item without an owner allows only what needs no login. So loaded sites are readable by all and changeable by none, and a campaign or unit without an owner is visible to nobody. Pass the item as stored: a copy without `owner` looks loaded.
- An `owner` sent in a body is refused as an unknown field. An edit's query.py takes the stored owner out before it checks the changed item.
- A person's own sites count only for them: `seen_by()` filters in the database, so a stranger's site can't be the nearest one.
- `add()` stores first, then counts, and deletes the new item if the count is over the limit. Many at once can't all be the last one. With no owner there's no limit.

## Tests

- `security/tests/test_security.py`: the rules against the table in `ARCHITECTURE.md`, read by `security/tests/architecture.py`.
- `security/tests/test_accounts.py`: on the test database. Sign-up, login, expiry, changed tokens, the key, the lockout, tries at the same moment. It types its own limits (`MAX_WRONG`, a week, the lengths), so a change to a constant fails it until the test changes too.
- `security/tests/test_captcha.py`: Cloudflare's answers, bad inputs and secrets, with `FakeCloudflare` from `security/tests/conftest.py`, shaped like its real answers.
- `security/tests/test_owners.py`: the filters, the limit, and many adds at once.
- `server/tests/test_permissions.py` checks every route against the same table.

## Traps

- The table in `ARCHITECTURE.md` and `security/security.py` must agree. `read_table()` takes the first table after the heading Permissions, the columns Create, Read, Update and Delete, the feature in backticks at the start of each row, the cell words Everyone, With an account, Its owner and Nobody, and the word loaded in a row. Rewording any of them breaks the tests, on purpose.
- Any `Bearer` login, even a made-up one, sent to a route with `needs()`, makes `read_login()` create the signing key in the database in use.
- Anyone who knows a username can lock that account for 15 minutes at a time. Whoever is logged in stays logged in. Since every try counts before the password is checked, 10 tries with passwords of the wrong length lock it too.
- A login stays valid until it's too old or its account's hash changes. There's no logout on the server.
- `{OWNER: None}` in MongoDB also matches a missing field: this is how `owned_by(None)` finds loaded items.
- `read_login()` returns `None` for anything wrong, which `server/shared.py` turns into a 401, even on routes open to visitors.

## To change it

- A new kind of item: a feature and its row in `security_recs`, a row in the table in [Permissions](../../ARCHITECTURE.md#permissions) with the same words, and `add()`, `owned_by()` or `seen_by()` in its query.py.
- A new kind of check besides `LOGIN` and `OWNER`: the check dicts, `is_permitted()`, and `ALLOWED` in `security/tests/architecture.py` if the table needs new words.
- The username or password rules: `USERNAME_PATTERN`, `MIN_PASSWORD`, `MAX_PASSWORD` and `NOT_A_USERNAME` in `security/accounts.py`. `server/account_endpoints.py` takes the password lengths from there but types the username's description. `frontend/src/components/AccountForm.jsx` types its own limits, and no test checks them. Then `security/tests/test_accounts.py` and the README.
- The lockout or login time: `MAX_WRONG`, `LOCK_SECONDS`, `LOGIN_SECONDS`, then the "10", "15 minutes" and "7 days" written in `server/account_endpoints.py`, `security/tests/test_accounts.py`, `frontend/src/limits.js` and the README.
- An account's item limits: the constant in that package's query.py, `frontend/src/limits.js`, and the sentence in [Permissions](../../ARCHITECTURE.md#permissions).
