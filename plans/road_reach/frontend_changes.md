# What people see change

The pages keep their shape. What changes is what they say about distance, the circle on the map, the largest radius,
and how a person adds a site of their own. The numbers change by themselves, since they come from the API.

## Words

| Where | Today | Afterwards |
| --- | --- | --- |
| The answer above the map, without a plan and with one (`frontend/src/answer.js`) | "45,007 people in Broome County have no vaccination site within 5 km", "32,422 more people in Broome County get a vaccination site within 5 km" | "... within 5 km by road" |
| The hints of the campaign form (`CampaignHints.jsx`), both sentences | "... have no vaccination site within 5 km.", "Everyone in Broome has a vaccination site within 5 km, so ..." | "... within 5 km by road." |
| The list of areas (`AreasTable.jsx`) | "Every area has a vaccination site within 5 km." | "... within 5 km by road." |
| The details of an area (`DotDetails.jsx`) | "The nearest vaccination site is 2.3 km away." | "... 2.3 km away by road." With none: "No vaccination site is within 25 km by road." |
| How it works (`HowPage.jsx`), the table and the text about Broome | "Access: a vaccination site is within the radius, in a straight line.", "An area has access if a vaccination site is within 5 km of that point." | "... within the radius by road.", "... within 5 km of that point by road." |
| Data and limits (`DataPage.jsx`, and its copy in `TextParts.jsx`) | "Distances are straight lines. A river or a hill in between doesn't count, and the way by road is longer." | Distances are by road, the shortest drive from the area's point, up to 25 km. Sites you add yourself are found by their address and measured by road too, with Google, when you save them. A unit's way between its stops is by road too, from Google. Both are straight lines when Google can't answer |
| Data and limits, the sources | "Streets behind the maps: ... no number depends on them" | A row for the roads that the distances come from, with their date and the number of road km, which its test compares with `README.md`, as it does for the other rows. The streets behind the maps stay a row of their own |
| Home (`HomePage.jsx`) | "Distances are straight lines, ..." | "Reach is measured by road, ..." |
| A route (`RouteView.jsx`, `SheetsPage.jsx`) | "500 doses, 29.8 km in a straight line", "Distances are straight lines from the last stop" | "... km by road, ... minutes of driving", or the straight line with the reason when Google can't answer ([routes.md](routes.md)) |
| Privacy and terms (`PrivacyPage.jsx`) | Vercel, OpenStreetMap and Cloudflare see something | Google too: the points of a unit's base and stops when a route is shown, and a site's address, with its county and state, and the points around it when you save one, with Google's privacy policy among the rules |

Each sentence is written once, in the file that shows it, and the tests name it from there, as today.

## The map

| What | Today | Afterwards | Why |
| --- | --- | --- | --- |
| The circle around a picked place (`CountyMap.jsx`) | Shows how far a site there would reach | Goes, with its test and its style | A circle is a straight line. Road km has no circle |
| The scale under the map | As long as the radius | Stays | It's a length on the map, not a reach |
| The radius box on the map page (`MapPage.jsx`) | Takes up to 20,037 km, its copy `MOST_KM` | Up to 25 km, `MAX_ROAD_KM` in `frontend/src/limits.js`, which `limits.test.js` checks against `access/validation.py`'s line, as it does for the other copies there. The details of an area use it too | The API refuses more |
| The radius in the campaign form | No top | 25, from the API's form: `FieldsForm.jsx` gives a number box its highest value from the field's `high_value`, as it gives the lowest from `low_value`, and `frontend/src/form.js` says so | The browser says so before it's sent |

## Adding a site

On the Sites page, with an account, as [own_sites.md](own_sites.md) describes.

| What | Today | Afterwards |
| --- | --- | --- |
| The form of a new site (`SitesPage.jsx`) | Its name, an address that may be left out, and further down its point, on a map with two boxes | Its name, then its address, which is needed, with a hint that Google finds it in this county. The map and its boxes are folded under "Set the point on the map instead". Once a point is set there, the address may be left out |
| When the API refuses the address | | The form says why, and opens the map |
| The message after a save | "Library added." | "Library added, found at 38 Hawley St, Binghamton, NY 13901, USA." When Google couldn't measure it, why its distances are straight lines, and that saving it again measures it |
| The list of sites | "You" in the column "Added by" | The same, and a site of yours whose distances are straight lines says so in its row |
| Editing a site of yours | Saved only with a change | The same, but one whose distances are straight lines can be saved without a change, which measures it again |
| The page Parts (`FormParts.jsx`) | The place on the map | Also the form of a site, with the map folded and with it open |

A unit's base is still set on the map.

## Saved answers

The frontend's tests read real answers of the API, saved in `frontend/src/testdata/`. These are saved again from the
run's own API, with the road km loaded. None of them needs an account:

- `areas.json`, `underserved.json`, `underservedNobody.json`: who has access
- `form.json`: the radius's highest value
- `vaccinationSites.json`: it still holds the pharmacies from before the country's data. Saved again with the others,
  so that they all come from one database

The answers of plans stay as they are: `deployment.json`, `scenarios.json`, the campaigns, the routes, `units.json`,
`candidateSites.json` and the empty ones. They share the IDs of units and sites with each other, and no test works
their picks out again, so they still fit together. Saved again from another database, they'd get new IDs, and the
Results page's tests would break.

### The sample and the example

The home page and `/example` show the sample campaign, saved in `data/bkup/demo.json` and `frontend/src/example/`.
Its numbers would no longer match the map. So the build gives the sample to an account in its own database, deletes
the old scenario that comes with it, optimizes the sample and runs its scenario of 500 doses again, saves it as
`make save_demo` does, and saves the example's answers again. `frontend/src/example/example.test.js` checks that they
agree. The tests of the home page take their numbers from the example then, as those of `/example` already do.

After the merge, the owner's own sample campaign in the live database is optimized again too, once the live database
has the road km ([the handoff](build_package/handoff.md)).

## Stays as it is

The colors, the squares, the legend, the list, the other forms, the order of a route, and every other page.
