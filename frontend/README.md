# Frontend

React app for the Mobile Vaccination Planner, built with Vite.

## Running it

```
cd frontend
npm install
npm run dev:local
```

The app runs at http://localhost:5173 and uses the API on your computer. To start
that, run `bash local.sh` from the top folder of the repo in another terminal.

To sign up, the API needs a key that checks whether you're a person: see "Backend"
in the [main README](../README.md#backend).

`npm run dev` uses the online API instead, so what you change there changes the
live data. You can log in there, but sign up on the online site itself: the check
that you're a person only works there.

## Accounts

Visitors can use the Map and Sites pages. The others ask to log in or sign up,
and show only what belongs to that account.

- `src/account.js` keeps the login in the browser's storage, so it stays after a
  reload and in other tabs. `src/api/client.js` sends it with every request, and
  forgets it once the API says it has ended.
- The sign-up form has Cloudflare's Turnstile widget. `VITE_TURNSTILE_SITE_KEY` in
  the `.env.*` files is its public key. The secret one is only in the API.

## Tests

To run the tests:

```
npm test
```

The tests never call an API. `src/testdata/` holds real answers of the API,
saved as they came, which the tests use in its place. The login in there is from a
database that's gone, so it opens nothing.
