---
sources: .env.example, frontend/.env.development, frontend/.env.localapi, frontend/.env.production, frontend/.env.test, frontend/vercel.json, frontend/vite.config.js, wsgi.py, local.sh, .github/workflows/main.yml, requirements.txt, common.mk, server/endpoints.py, data/db_connect.py, security/captcha.py
checked: e8827bd
---

# Operations

Settings by name, GitHub's jobs, Vercel, and the live data. Names only: values live in `.env` (never committed), in Vercel's settings, or in the `frontend/.env.*` files. How to run it on one computer is in [Running it yourself](../README.md#running-it-yourself) and [Running it](../frontend/README.md#running-it). What goes wrong there is on [pitfalls](pitfalls.md).

## Settings

| Name | Read by | What it does |
| --- | --- | --- |
| `CLOUD_MONGO` | `connect_db()` in `data/db_connect.py` | `1` uses `MONGO_URI`, anything else the local MongoDB. `common.mk` sets it to 0 for every make target, so it has to be on the make line |
| `MONGO_URI` | `connect_db()` | the cloud database's connection string, needed when `CLOUD_MONGO` is 1 |
| `TURNSTILE_SECRET` | `check()` in `security/captcha.py`, on each sign-up | the secret key of the Turnstile widget |
| `VITE_API_URL` | `frontend/src/api/client.js`, the build in `frontend/vite.config.js`, `frontend/src/vercel.test.js` | the API the frontend talks to |
| `VITE_TURNSTILE_SITE_KEY` | `frontend/src/components/PersonCheck.jsx` | the public key of the Turnstile widget |
| `FLASK_APP` | set by `local.sh` | which app `flask run --debug` starts, on port 8000, from the top folder |
| `FLASK_SKIP_DOTENV` | Flask | set to 1 to stop `flask run` reading a `.env` by itself. See [pitfalls](pitfalls.md) |

- The server reads its settings with `.strip()`, so values from a `.env` written on Windows still work. A new setting needs the same.
- `.env.example` shows every server setting, with Cloudflare's test key, which lets anyone sign up. Use it only on your own computer.
- Without a `TURNSTILE_SECRET`, with a wrong one, or when Cloudflare can't be reached, sign-up answers 503 and the log says which.
- On its first read or write, the API logs which database it uses: for the cloud one, only the host, never the password.
- The API answers pages from any address: `server/endpoints.py` uses flask-cors's defaults, and names no frontend address.

## GitHub

The workflow `Tests` in `.github/workflows/main.yml` has two jobs. `build` lints and tests the API, then the frontend. `wiki` runs the wiki's check. See [testing](testing.md).

## Vercel

- Two projects deploy `master`: the API from the top folder, and the frontend from `frontend/`.
- The API: Vercel finds the Flask app in `wsgi.py`, which imports it from `server/endpoints.py`, and installs `requirements.txt`. The versions there are exact, since Vercel installs them at every deploy.
- The frontend: Vercel runs the build, then serves the files with the rewrites and headers of `frontend/vercel.json`.
- A push to `master` goes live once the job `build` has passed: both projects wait for that check by name. A push whose tests fail never goes live.
- The database settings are set on Vercel for Production only. Without `CLOUD_MONGO`, `connect_db()` falls back to a local MongoDB, which a preview doesn't have, so a preview of a branch can't reach the live database.
- A firewall rule on Vercel limits how many requests one address can send. It isn't in the repo.

## The live data

- The live database holds the loaded data and everything people added. `make load_data` with `CLOUD_MONGO=1` on the make line and `MONGO_URI` set loads it there, and keeps people's own items. See [data load flow](flows/data-load.md).
- Nothing in the repo backs up accounts or what people added. `make save_demo` saves only one account's sample, without the account or the signing key.
- What reaches the live API from a computer: `npm run dev`, and a frontend build or preview made with the live API. See [pitfalls](pitfalls.md).
