# Mobile Vaccination Planner

A web app that helps an organization decide where to send a limited number of
mobile vaccination clinics. It finds the neighborhoods with no vaccination site
nearby, picks the clinic locations that would reach the most people, and splits
the available doses among them.

It is a class project and uses data for New York State. The demo county is
Broome County (the city of Binghamton and its rural surroundings).

The app measures geographic access only. It doesn't try to predict who
medically needs a vaccine.

## Status

The project is still being built.

| Part | State |
| --- | --- |
| Geographic data: states, counties, census tracts, sites | Working |
| Sites: list, add, update and delete | Working |
| Access: who has a site nearby, who doesn't, and whom a candidate site would reach | Working in the API, and on the map |
| Campaigns: create, edit, delete, and move through their lifecycle | Working |
| Choosing sites and splitting doses, with saved results and what-if scenarios | Working |
| Routing: which mobile unit visits each site, and when | Working |
| Mobile units: list, add, update and delete | Working |
| Frontend | Working: campaigns with their results, what-if scenarios and routes, the map, both kinds of sites, and mobile units |
| Accounts | Working: anyone can sign up. Everyone sees the map's data, and each account has its own campaigns, mobile units and sites |

## How it works

1. **Find who lacks access.** A census tract is served if an active vaccination
   site is within the service radius of the point its residents live around.
   The default radius is 5 km, in a straight line.
2. **See what each location could reach.** For each place that could host a
   clinic, such as a library, school or town hall, find the unserved tracts
   within the radius.
3. **Pick locations one at a time.** Choose the one that reaches the most
   people, mark them as covered, then score the rest again. This way nobody is
   counted twice.
4. **Split the doses.** Each chosen location gets doses for the people it newly
   reaches, up to its capacity and the doses left.

[docs/access_algorithm.md](docs/access_algorithm.md) has a worked example.

## Getting started

You need:

- Linux, macOS or Windows with WSL
- Python 3 (CI uses 3.13) and `make`
- MongoDB running on its default port, 27017
  ([how to install it on WSL](docs/InstallingMongoDBOnWSL.md))
- Node.js 22.22.2+, 24.15+ or 26+, for the frontend

### Backend

Run these from the top folder of the repo:

```bash
python3 -m venv .venv
source .venv/bin/activate
make dev_env        # install the Python packages
make load_data      # load the New York data into MongoDB
bash local.sh       # start the API
```

The API runs at http://127.0.0.1:8000, and that page has interactive
documentation for every endpoint.

`make load_data` replaces the states, counties, areas and sites that it loaded
before. It leaves alone what people with an account added: their own sites,
campaigns, results and mobile units.

To sign up on your computer, the API needs a key that checks whether you're a
person. Copy `.env.example` to `.env`, which has a test key that always says yes,
and load the file before `bash local.sh`:

```bash
set -a; source .env; set +a
```

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev:local   # use the API on your computer
```

Then open http://localhost:5173.

### Using a cloud database

The app uses local MongoDB unless you tell it otherwise. To use MongoDB Atlas,
fill in `MONGO_URI` in `.env`, set `CLOUD_MONGO='1'`, and load the file as above
before starting the API. On a server, `TURNSTILE_SECRET` has to be the secret key
of your own [Cloudflare Turnstile](https://developers.cloudflare.com/turnstile/)
widget. Without one, nobody can sign up. Its site key goes in
`frontend/.env.production`.

To load the data into the cloud database, run `make load_data CLOUD_MONGO=1`.
It replaces the loaded sites there too. Never commit `.env`.

## API

| Endpoint | Methods | What it does |
| --- | --- | --- |
| `/signup` | POST | Make an account, and log in |
| `/login` | POST | Log in |
| `/vaccination-sites` | GET, POST | List or add existing vaccination sites |
| `/vaccination-sites/<id>` | GET, PUT, DELETE | Get, update or delete one |
| `/candidate-sites` | GET, POST | List or add places that could host a clinic |
| `/candidate-sites/<id>` | GET, PUT, DELETE | Get, update or delete one |
| `/candidate-sites/<id>/coverage` | GET | The people without access that one would reach |
| `/areas` | GET | A county's census tracts, and whether each has access |
| `/areas/<id>/access` | GET | Whether a census tract has access, and to which sites |
| `/areas/<id>/nearest-provider` | GET | The vaccination site nearest a tract |
| `/access/underserved` | GET | A county's tracts without access, biggest population first |
| `/campaigns` | GET, POST | List or create campaigns |
| `/campaigns/<id>` | GET, PUT, DELETE | Get, edit or delete one |
| `/campaigns/<id>/<action>` | POST | `approve`, `deploy`, `reopen` or `archive` one |
| `/campaigns/<id>/optimize` | POST | Choose its sites and the doses for each |
| `/campaigns/<id>/deployment` | GET | Get those results again |
| `/campaigns/<id>/simulate` | POST | Try other limits without changing the campaign |
| `/campaigns/<id>/scenarios` | GET | List what was tried, to compare |
| `/campaigns/form` | GET | Describe the form for a new campaign |
| `/deployments/<id>/route` | GET | Plan which mobile unit visits each chosen site, and when |
| `/mobile-units` | GET, POST | List or add the vehicles that run clinics |
| `/mobile-units/<id>` | GET, PUT, DELETE | Get, update or delete one |
| `/states` | GET | List the states |
| `/states/<code>/counties` | GET | List a state's counties |
| `/endpoints` | GET | List every endpoint |

- **County:** the lists of sites, `/areas` and `/access/underserved` need
  `?county=` and a county FIPS code, for example `/candidate-sites?county=36007`
  for Broome County.
- **Radius:** `/areas` and the access and coverage endpoints take `?radius=` in km. The
  default is 5.
- **Tracts:** a tract's id is its 11-digit GEOID, such as `36007000100`.
- **Updates:** a `PUT` takes only the fields to change.
- **Text:** a name or an address has at most 200 characters.
- **Login:** campaigns, results, routes and mobile units need an
  [account](#accounts), and so does adding, updating or deleting a site. The rest
  works without one.

A request that is refused gets the reason in `message`. The status is 400 if
it's invalid, 401 if it needs a login or has one that ended, 403 for a change to
a loaded site, 404 if what it asks for doesn't exist or is someone else's, and 409
if a campaign can't be changed right now. A body has to be sent as
`application/json` (415 if not) and be at most 1 MB (413 if not).

### Accounts

Signing up takes a `username` of 3 to 30 letters, digits, dots, dashes or
underscores, a `password` of 12 to 128 characters, and a `captcha_token`, which
Cloudflare Turnstile gives people on the sign-up form:

```bash
curl -X POST http://127.0.0.1:8000/signup \
  -H 'Content-Type: application/json' \
  -d '{"username": "nihaal", "password": "a long password", "captcha_token": "test"}'
```

With the test key in `.env.example`, any `captcha_token` will do. The status is 409
if the username is taken, and 503 if there's no key or Cloudflare can't be reached.

Both this and `/login`, which takes the other two, answer with a `token` that
works for 7 days. A wrong username or password gets a 401. After 10 wrong
passwords, the account takes no logins for 15 minutes (429). A forgotten password
can't be reset.

Send the token with each request, as in the examples below. To try them, put yours
in a variable:

```bash
TOKEN='<token>'
curl http://127.0.0.1:8000/mobile-units -H "Authorization: Bearer $TOKEN"
```

You're the `owner` of what you add, and nobody else can see or change it. Your own
sites are on your map, and your campaigns use them along with the loaded ones. They
use only your own mobile units. An account can have 100 sites of each kind, 20
mobile units and 20 campaigns. Nobody can change the loaded sites.

### Mobile units

A mobile unit has the most doses it can give in a campaign, the days and hours it
works, and the base it starts from. Set `active` to `false` while it can't be
sent out. The routes of campaigns that have it then go without it, and those
campaigns can't be optimized again until you take it out of them.

```bash
curl -X POST http://127.0.0.1:8000/mobile-units \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name": "Van 1", "dose_capacity": 500, "active": true,
       "operating_window": {"days": ["Mon", "Tue", "Wed", "Thu", "Fri"],
                            "start": "09:00", "end": "17:00"},
       "base_location": {"type": "Point", "coordinates": [-75.9121, 42.0965]}}'
```

Coordinates are longitude first. The days are `Mon` to `Sun`, and the times are on
a 24-hour clock. A candidate site can have hours in the same format, as its
`availability`.

### Campaigns

A campaign says which mobile units go, from which day to which, and how many
doses there are. It takes the ids of the units, so add those first:

```bash
curl -X POST http://127.0.0.1:8000/campaigns \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name": "Broome flu clinics", "county_fips": "36007",
       "available_doses": 1500, "unit_ids": ["<id>", "<id>", "<id>"],
       "first_day": "2027-01-11", "last_day": "2027-01-12",
       "radius_km": 5}'
```

Optimize it, with the `id` you get back, to choose the sites. Each unit visits
one site on every day it works, so a plan has at most as many sites as the units'
working days between the two dates, added up. Three units that work Monday to
Friday can visit six sites here. The plan can't use more doses than the units
carry together either.

```bash
curl -X POST http://127.0.0.1:8000/campaigns/<id>/optimize \
  -H "Authorization: Bearer $TOKEN"
```

The results list the chosen sites, with the doses for each, and the share of
people with access before and after. They are saved, so
`/campaigns/<id>/deployment` returns them again. They keep each site's name,
address and location, in case the site is deleted later.

A campaign starts as a Draft, then goes through Optimized, Approved, Deployed
and Archived, and lists the `actions` it allows now. Changing its settings makes
it a Draft again, with no results. Once it's Deployed or Archived it can't be
edited. Deleting it deletes its results and scenarios.

Each campaign also has a `version`, which is different whenever the campaign is.
Add `?version=` with the one you were shown to an edit, an action, `optimize` or a
delete, and it's refused with a 409 if someone has changed the campaign since.

To see what would happen with fewer doses, say, simulate it:

```bash
curl -X POST http://127.0.0.1:8000/campaigns/<id>/simulate \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"available_doses": 500}'
```

This works whatever the campaign's status, and changes neither the campaign nor
its results. Send any of `available_doses`, `unit_ids`, `first_day`, `last_day`,
`radius_km` and `unavailable_site_ids`, a list of candidate sites to leave out.
`/campaigns/<id>/scenarios` lists the scenarios with the settings they used. Only
the newest 20 are kept.

### Routes

To see which unit visits each chosen site, and when, ask for the route:

```bash
curl http://127.0.0.1:8000/deployments/<id>/route -H "Authorization: Bearer $TOKEN"
```

The `id` is the one in a campaign's results or in a scenario, not the campaign's
own. A unit visits one site a day, on the days it works between the campaign's
first and last day, so each visit has a `date`, a `start` and an `end`. Sites that
no unit can take are under `unassigned`, with the reason. The share of people with access in
the results counts those sites too.

The route isn't saved: it always uses the units and opening hours as they are
now. [docs/routing.md](docs/routing.md) explains how the sites are split.

## Tests

```bash
export PYTHONPATH=$(pwd)
make all_tests      # flake8 and pytest for every Python package

cd frontend
npm run lint
npm test
```

The Python tests need MongoDB running. They use a separate database,
`seDB_test`, so your data is safe, but two runs at the same time will break each
other.

GitHub Actions runs all of these on every push and pull request to `master`, and
Vercel deploys the API and the frontend on every push to `master`.

`make prod` isn't only a build: it runs the tests, then commits every change to
the files git already tracks and pushes to `master`.

## Project layout

| Folder | What's in it |
| --- | --- |
| `server/` | The Flask API: `endpoints.py` creates the app, and each `*_endpoints.py` file has one group of endpoints |
| `campaigns/` | Campaigns: their checks, storage, lifecycle and form |
| `deployments/` | Running the optimizer on campaigns and scenarios, the results it saves, and their routes |
| `mobile_units/` | The vehicles that run clinics: their checks and storage |
| `access/` | Access analysis, choosing sites and splitting doses |
| `routing/` | Assigning sites to mobile units, and the order and days of the visits |
| `states/`, `counties/`, `areas/`, `vaccination_sites/`, `candidate_sites/` | One package per kind of data: source files, loader and queries |
| `geo/` | Coordinates and distances |
| `data/` | `db_connect.py`, the only code that talks to MongoDB, and the checks the packages share |
| `frontend/` | The React app |
| `security/` | Accounts, logins, and the rules for who can do what |
| `docs/` | Design notes |
| `examples/`, `data/manus/` | Starter code from the course; campaigns use the form helpers in `examples/` |

## More documentation

- [ARCHITECTURE.md](ARCHITECTURE.md): the full design, planned endpoints and
  build order
- [Geospatial data design](docs/data/geospatial_design.md): collections,
  queries and validation rules
- [Access model](docs/access_model.md) and
  [data contract](docs/access_contract.md): what counts as access, and the
  optimizer's inputs and outputs
- [Routing](docs/routing.md): how the chosen sites are split among mobile units

## Data sources

- **Population and locations:** US Census Bureau, 2020 Centers of Population
- **Vaccination sites:** retail pharmacies in the New York State Medicaid
  Enrolled Provider Listing, standing in for existing vaccination sites
- **Libraries, colleges and public schools:** New York State Education
  Department
- **Town halls:** USGS National Map
- **Community centers and the map's streets:** © OpenStreetMap contributors, available under the
  [Open Database License](https://www.openstreetmap.org/copyright)

Each data package's README lists its source files and when they were downloaded.

## License

[GNU General Public License v3.0](LICENSE)
