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

`npm run dev` uses the online API instead, so what you change there changes the
live data.

To run the tests:

```
npm test
```

The tests never call an API. `src/testdata/` holds real answers of the API,
saved as they came, which the tests use in its place.
