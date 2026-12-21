# ![Reach, mobile clinic planning](docs/images/logo.svg)

A web app that helps an organization decide where to send a limited number of
mobile vaccination clinics. It finds the neighborhoods with no vaccination site
nearby, picks the clinic locations that would reach the most people, splits the
doses among them, and plans which van goes where on which day.

**[Open the live site](https://vaccination-planner.vercel.app)**. The map and the
sites are open to everyone. To plan a campaign, sign up with a username and a
password.

![Under the answer "32,422 more people in Broome County get a vaccination site within 5 km", a map of Broome County on gray streets, in squares A to F and 1 to 5: 45 areas with access as light blue circles, 7 that gain access as dark blue rings with a filled center, 5 without as open orange rings, and the six clinic sites the app chose, numbered. Small squares are pharmacies and places that could host a clinic](docs/images/map.jpg)

Each circle is an area, sized by its people: light blue if a vaccination site is
within 5 km, an open orange ring if not, and a dark blue ring if the plan brings one
that close. The numbered squares are the plan's clinic sites.

In this example, three mobile units with 1,500 doses go out for two days in Broome
County, around the city of Binghamton. The share of people with a vaccination site
within 5 km goes from 77.35% to 93.67%, which is 32,422 more people: an area counts
as reached when a clinic comes within 5 km of it for a day.
[See the example plan](https://vaccination-planner.vercel.app/example), without an
account.

## What it covers

- **New York State:** all 62 counties, as 5,411 census tracts. The data of the
  other 49 states and DC is built and checked too, but they aren't on yet: they
  wait for a frontend that can pick a state.
- **Existing vaccination sites:** 4,674 pharmacies in New York, and those of the
  other states, since one across the state line counts for people on this side.
- **Where a clinic could go:** 7,946 places: 4,831 public schools, 1,220 town halls,
  1,055 libraries, 535 community centers and 305 colleges.

## What it doesn't

- **It doesn't judge who needs a vaccine.** It only measures how far away people
  are from a place to get one.
- **Distances are straight lines,** not roads. The trip can be longer.
- **The population is from the 2020 Census,** and all people of a census tract
  count as living at one point, the center of its population.
- **Pharmacies stand in for all vaccination sites.** Clinics and hospitals aren't
  in the data, and it doesn't say which vaccines a pharmacy gives.
- **Reaching an area isn't vaccinating everyone in it.** An area counts as reached
  when a clinic comes within the radius for a day, even if it has fewer doses
  than the area has people.

## How to use it

1. **Look at the map** ("Open the map"). Pick a county and a radius to see who has
   no vaccination site nearby.
2. **Add your mobile units,** after you've signed up ("Sign up"): on the page
   "Mobile units", say where each starts, the days and hours it works, and how many
   doses it carries ("Add mobile unit").
3. **Create a campaign** on the page "Campaigns". Say which units go, from which day
   to which, and with how many doses ("Create campaign"). While you fill in the
   form, the box "What limits this plan" says how far the plan can go:

   ![The form New campaign, filled in for Broome with 1500 doses, three mobile units and two days, and below it the box What limits this plan: 45,007 people in Broome have no vaccination site within 5 km, and three units work six days in all, so up to six sites](docs/images/campaign-form.png)

4. **Optimize it** ("Optimize", in the campaign's row). The app picks the sites and
   the doses for each.
5. **See who goes where, and when,** under "Who goes where" in the results. The
   link "Route sheets" opens one sheet for each mobile unit's crew, to print:

   ![Who goes where: one timetable for each of the three mobile units, with two stops each: the stop's number, the day, the hours, the place and its address, its square on the map, the doses and the distance](docs/images/route.png)

6. **Try other settings,** such as fewer doses, one mobile unit less or a site left
   out ("Run scenario"), and compare the plans under "Compare":

   ![Compare: the campaign's results and three scenarios with 500 doses, one mobile unit less and January 11 only, with the share of people with access going from 77.35% to 93.67%, 85.23%, 90.27% and 87.82%](docs/images/results.png)

7. **Approve and deploy it** ("Approve", "Deploy") once you're happy with it. A
   campaign that's deployed can't be edited anymore.

What you add is private: nobody else can see or change your sites, mobile units
and campaigns.

## How it works

1. **Find who lacks access.** A census tract has access if an active vaccination
   site is within the service radius of the point its residents live around.
   The default radius is 5 km.
2. **See what each location could reach.** For each place that could host a
   clinic, find the tracts without access within the radius.
3. **Pick locations one at a time.** Choose the one that reaches the most
   people, mark them as covered, then score the rest again. This way nobody is
   counted twice.
4. **Split the doses.** Each chosen location gets doses for the people it newly
   reaches, up to its capacity and the doses left.
5. **Plan the route.** Split the locations among the units, and give each visit a
   day when the unit works and the place is open.

[docs/access_algorithm.md](docs/access_algorithm.md) has a worked example, and
[docs/routing.md](docs/routing.md) the rules for the routes.

## Running it yourself

You need:

- Linux, macOS or Windows with WSL
- Python 3.11 or newer (CI uses 3.13) and `make`
- MongoDB running on its default port, 27017
  ([how to install it on WSL](docs/InstallingMongoDBOnWSL.md))
- Node.js 22.22.2+, 24.15+ or 26+, for the frontend

### Backend

Run these from the top folder of the repo:

```bash
python3 -m venv .venv
source .venv/bin/activate
make dev_env        # install the Python packages
make load_data      # load the data into MongoDB
cp .env.example .env
set -a; source .env; set +a
bash local.sh       # start the API
```

The API runs at http://127.0.0.1:8000, and that page has interactive
documentation for every endpoint.

`.env` has a test key for the check that a person is signing up, which always says
yes. Without it, nobody can sign up. Load the file again in every new terminal.

`make load_data` can be run again at any time. It only writes what has changed in
the source files, and leaves alone what people with an account added: their own
sites, campaigns, results and mobile units. It loads the pharmacies and places of
every state, and the areas of the states listed in `areas/states_on.txt`, which
is only New York.

`make check_data` runs checks 1 to 3, 5 to 7, 9 and 10 of
[the checks](plans/usa_data/checks.md) on the data of every state, from the
files and without a database. Some states fail one, as
[the results](plans/usa_data/states.md#checked-on-2026-12-21) say, so it exits
with 1.

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev:local   # use the API on your computer
```

Then open http://localhost:5173.

### The sample campaign

The example in the screenshots is in `data/bkup/demo.json`: three mobile units,
the campaign with its results, and a scenario with 500 doses. The other two
scenarios in the picture of "Compare" were added with "Run scenario". Sign up on your
computer, then give it to your account:

```bash
make load_demo OWNER=<username>
```

### Using a cloud database

The app uses local MongoDB unless you tell it otherwise. To use MongoDB Atlas,
fill in `MONGO_URI` in `.env`, set `CLOUD_MONGO='1'`, and load the file as above
before starting the API. On a server, `TURNSTILE_SECRET` has to be the secret key
of your own [Cloudflare Turnstile](https://developers.cloudflare.com/turnstile/)
widget. Its site key goes in `frontend/.env.production`.

To load the data into the cloud database, run `make load_data CLOUD_MONGO=1`.
Never commit `.env`.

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
| `/hello` | GET | Check that the API is running |

- **County:** the lists of sites, `/areas` and `/access/underserved` need
  `?county=` and a county FIPS code, for example `/candidate-sites?county=36007`
  for Broome County.
- **Radius:** `/areas` and the access and coverage endpoints take `?radius=` in
  km. The default is 5.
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
  -d '{"username": "planner", "password": "a long password", "captcha_token": "test"}'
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
no unit can take are under `unassigned`, with the reason. The share of people with
access in the results counts those sites too.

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

GitHub Actions runs all of these on every push and pull request to `master`. Vercel
builds the API and the frontend on every push to `master`, and puts them live once
the tests have passed.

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
| `data/` | `db_connect.py`, the only code that talks to MongoDB, the checks the packages share, and the sample campaign |
| `frontend/` | The React app |
| `security/` | Accounts, logins, and the rules for who can do what |
| `docs/` | Design notes |
| `examples/` | Helpers to describe a form, which the campaign form uses |

## More documentation

- [ARCHITECTURE.md](ARCHITECTURE.md): how the app works, and why it works that
  way
- [Geospatial data design](docs/data/geospatial_design.md): collections,
  queries and validation rules
- [Access model](docs/access_model.md) and
  [data contract](docs/access_contract.md): what counts as access, and the
  optimizer's inputs and outputs
- [Routing](docs/routing.md): how the chosen sites are split among mobile units

## Data sources

- **Population and locations:** US Census Bureau, 2020 Centers of Population
- **Vaccination sites:** the retail pharmacies in the networks of Medicare's
  drug plans, with their names and addresses from the federal provider registry
  (NPPES), placed by the Census Geocoder, Medicare's supplier list and
  OpenStreetMap
- **Public schools and colleges:** the National Center for Education
  Statistics (NCES)
- **Libraries:** the Public Libraries Survey of the Institute of Museum and
  Library Services
- **Town halls:** USGS National Map
- **Community centers and the map's streets:** © OpenStreetMap contributors,
  available under the
  [Open Database License](https://www.openstreetmap.org/copyright)
- **Typefaces:** Montserrat and Public Sans, both under the SIL Open Font
  License

Each data package's README lists its source files and when they were downloaded.

## License

[GNU General Public License v3.0](LICENSE)
