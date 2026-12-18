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

## Pages

Everyone can use the home page `/`, the map `/map` (with `?county=` and `?radius=`,
or `?campaign=`), `/sites`, `/example`, `/how-it-works`, `/data`, `/privacy`,
`/accessibility`, `/login` and `/signup`. `/campaigns`, `/campaigns/<id>/results`,
`/campaigns/<id>/sheets`, `/units` and `/account` ask to log in first, and show
only what belongs to that account. `src/pages.js` lists them all.

With the development server, `/parts` shows every part of the design in each of
its states. The build leaves it out.

## Styles

Plain CSS in `src/styles/`, one file for each kind of page. `values.css` is the
only file with colors, type sizes and corners: the others use its variables.

## Page files

`npm run build` writes one HTML file for each public page, with its title, its
description and the page's first words, and `app.html` for the private pages,
`404.html`, `sitemap.xml` and `robots.txt`. The plugin that does it is in
`vite.config.js`, and the words only it needs are in `src/pageWords.js`.
`vercel.json` tells Vercel which file answers which address, and sets the security
headers. `src/vercel.test.js` checks that each page has a file or a rewrite.

To try the files and the headers on your computer, with the API of `local.sh`:

```
npx vite build --mode localapi
npx vite preview --mode localapi
```

Then open http://localhost:4173. Preview answers like Vercel, also with the 404.
Don't run these with the online API: the build would put its address in the files.

## The example plan

`src/example/` holds the sample campaign of `data/bkup/demo.json`, with the areas of
Broome County and the route, as the API gave them. The home page and `/example`
show it without an account and without the API. `src/example/example.test.js`
checks that it's still the same as `demo.json`.

## Accounts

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
