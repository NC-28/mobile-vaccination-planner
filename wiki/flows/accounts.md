---
sources: server/account_endpoints.py, server/shared.py, security/accounts.py, security/captcha.py, data/checks.py, frontend/src/api/client.js, frontend/src/App.jsx, frontend/src/next.js, frontend/src/account.js, frontend/src/components/AccountForm.jsx, frontend/src/components/PersonCheck.jsx, frontend/src/pages/AccountPage.jsx, frontend/src/components/Header.jsx
checked: 8d37fb8
---

# Sign up, log in, and the login

This happens when someone signs up or logs in at `/signup` or `/login`. It ends with a login, a signed token that the browser keeps and sends with every request for 7 days. What a person can do with one is in [Permissions](../../ARCHITECTURE.md#permissions), and the API's side in [Accounts](../../README.md#accounts).

## Steps: sign up

1. `AccountForm` (`frontend/src/components/AccountForm.jsx`) in its sign-up mode shows `PersonCheck` (`frontend/src/components/PersonCheck.jsx`). That loads Cloudflare's Turnstile script from `SCRIPT_URL` and draws the widget with `VITE_TURNSTILE_SITE_KEY`. Its callback hands the form a proof, and an expired one is dropped.
2. The form checks the name and password lengths first, with copies of the limits in `frontend/src/components/AccountForm.jsx` that no test compares. It leaves out the longest password on purpose, since a browser would cut a longer one without a word. Without a proof, the form says `NO_PROOF_MSG` and sends nothing. With one, `signUp()` in `frontend/src/api/client.js` posts the username, the password and the proof, as `captcha_token`, to `/signup`.
3. `SignUp.post()` in `server/account_endpoints.py` reads the body with `json_object()`, refuses missing or other fields with `check_fields()`, and calls `sign_up()` in `security/accounts.py`.
4. `sign_up()` checks the username against `USERNAME_PATTERN` in small letters, the password's length, and whether the name is taken. Then, last, since a proof works only once, `check()` in `security/captcha.py` asks Cloudflare with `TURNSTILE_SECRET`.
5. It stores the account with the username as `_id` and only a hash of the password. If someone took the name a moment before, MongoDB refuses the same `_id`, and the answer is 409.
6. It answers 201 with the username and a token from `make_login()`.
7. The form calls `setAccount()` in `frontend/src/account.js`, which keeps it in the browser's storage. The `/signup` and `/login` routes in `frontend/src/App.jsx` then go on to `safeNext()` of `?next=` (`frontend/src/next.js`), the private page that sent the person there. `<main>` is keyed by the username, so nothing of a former account stays on screen. If sign-up failed, the form gets a new proof, since the old one may be used up.

## Steps: log in

1. `logIn()` posts the username and password to `/login`. `LogIn.post()` checks the fields and calls `log_in()`.
2. `log_in()` refuses a username or password that isn't text with 400 `NOT_TEXT`. A name that doesn't fit `USERNAME_PATTERN` gets `WRONG` without a try being counted. For any other, `_count_try()` counts the try as wrong before the password is checked, or refuses at once if the account is locked. The 10th wrong one in a row locks it for 15 minutes (`MAX_WRONG`, `LOCK_SECONDS`).
3. If the hash matches, the count goes back to 0 and the answer is the username and a token, as for sign-up.

## The token

- `make_login()` signs the username and `_code()` of the account, 16 characters of a hash of its password hash, with the signing key, using SHA-384.
- `read_login()` checks the signature and an age of at most `LOGIN_SECONDS`, then reads the account and compares the code. So a deleted account's logins end, even if the name is taken again.
- `_signing_key()` reads the key from `secrets`, and makes one the first time. Deleting it ends every login at once.
- Log out is only in the browser: `setAccount(null)` from the header or the Account page. The token itself stays valid until it ends, since the server keeps no sessions.

## What can go wrong

| What | Where | Status and message |
| --- | --- | --- |
| A field missing, another field, or not text | `check_fields()`, `log_in()` | 400 |
| A username or password of the wrong form, on sign-up | `sign_up()` | 400, `NOT_A_USERNAME` or `NOT_A_PASSWORD` |
| The name is taken | `sign_up()` | 409, `TAKEN` |
| A proof that's missing or too long, or that Cloudflare calls wrong, used or old | `check()` | 400, `NOT_A_PROOF` |
| No secret, a wrong one, or no clear answer from Cloudflare | `check()` | 503, `UNAVAILABLE` |
| A wrong password, or no such account | `log_in()` | 401, `WRONG`, the same for both |
| Too many wrong passwords | `_count_try()` | 429, `LOCKED` |
| A login that ended, later on | `current_account()` in `server/shared.py` | 401 on any route with `needs()`. `send()` calls `setAccount(null, { ended: true })`, and `frontend/src/App.jsx` shows `ENDED_MSG` until the next login. See [request flow](request.md) |

## What's saved, and what's worked out on each request

- Saved in `accounts`: the username as `_id`, `password_hash`, `wrong_passwords` and `locked_until`. Saved in `secrets`: the signing key.
- Saved in the browser: the username and token under `ACCOUNT_KEY`. With the storage blocked, the login lasts until the page closes.
- Worked out on each request: who sends it, from the token, the key and the account.
