# Candidate site code

This directory contains the code and data for candidate sites: buildings
that could host a mobile vaccination clinic, in the 50 states and DC.

To build `built_data/`: `python -m candidate_sites.build --cache <folder>`,
again while it says that it stopped, since it stops after 9 minutes. To load:
`python -m candidate_sites.load`

## Loading

Each place with a name becomes one site with its name, address, type
(`school`, `college`, `library`, `town_hall` or `community_center`), county
and location. The rules are in
[candidate_sites.md](../plans/usa_data/candidate_sites.md). The loader prints
how many places each rule leaves out.

- County: the one the source names, if the 2020 Census has it, however far
  the place is from the county's people. Otherwise the county of the nearest
  census tract of the state that the source names: so for town halls and
  community centers, which name no county, and always in Connecticut, whose
  sources name planning regions. A place whose source names a county of
  another state is refused, and listed.
- Capacity: 250 doses for every site, the "approximately 250 vaccinations/day
  capacity" FEMA's Community Vaccination Centers Playbook (April 23, 2021,
  Appendix A) gives a Type 5 (mobile) clinic:
  https://www.fema.gov/sites/default/files/documents/fema_community-vaccination-centers_playbook_04-23-2021.pdf.
  It assumes one clinic day per site. The clinic's staff, not the building,
  set the number, so it doesn't vary by site type. It is a planning figure,
  not data about the building. FEMA asks for at least 2,500 sq ft; the
  sources give no floor area that's used, so every building is assumed big
  enough.

## Public schools

`raw_data/nces_public_schools.txt`: the public school locations of NCES's
EDGE program for the school year 2025-26, published 2026-12-11
(https://nces.ed.gov/programs/edge/Geographic/SchoolLocations). It's the
`.TXT` of `EDGE_GEOCODE_PUBLICSCH_2526.zip`, downloaded on 2026-12-20, as it
is in the zip: separated by `|`, without a header row, UTF-8. Public domain.

Left out: schools in a detention center, by words in their name, and the
schools that are online only, in `built_data/nces_online_schools.csv`. The
build step makes it from NCES's school characteristics of 2024-25, read on
2026-12-20
(https://nces.ed.gov/opengis/rest/services/K12_School_Locations/EDGE_ADMINDATA_PUBLICSCH_2425/MapServer/1):
the schools whose `VIRTUAL` is `Full Virtual`, and of the schools that
aren't in the characteristics yet, those with "virtual" or "online" in their
name. It keeps only their IDs: the characteristics come from a web service,
page by page, not as one file to keep, and only the IDs are needed.

## Colleges

`raw_data/nces_colleges.txt`: the postsecondary school locations of NCES's
EDGE program for 2025-26, published 2026-09-25
(https://nces.ed.gov/programs/edge/Geographic/SchoolLocations): the `.TXT` of
`EDGE_GEOCODE_POSTSECSCH_2526.zip`, downloaded on 2026-12-20, as it is in the
zip, in the same form as the schools' file. Public domain.

`built_data/nces_college_types.csv`: `UNITID`, `DEGGRANT`, `SECTOR` and
`CYACTIVE` of every college in NCES's directory of 2024, `HD2024.csv` in
https://nces.ed.gov/ipeds/datacenter/data/HD2024.zip, read on 2026-12-20.
The directory also names people and has phone numbers, which stay out. Kept:
colleges that give degrees, are active and aren't only an office, and the
branches of those. Left out too: college programs in a prison.

## Libraries

`built_data/imls_libraries.csv`: the 12 columns used of the outlet file
`pls_fy24_outlet_pud24i.csv` of the Public Libraries Survey 2024, by the
Institute of Museum and Library Services
(https://www.imls.gov/research-evaluation/surveys/public-libraries-survey-pls),
in https://www.imls.gov/sites/default/files/2026-06/pls_fy2024_csv.zip, read
on 2026-12-20. The phone numbers stay out. Public domain. Kept: main
libraries and branches that aren't closed for now. The county is the first
five digits of the census tract that the survey gives.

## Town halls

`raw_data/usgs_townhalls_1.geojson` and on: the city, town and village halls
of the USGS National Map structures service, layer 4, City/Town Halls
(https://carto.nationalmap.gov/arcgis/rest/services/structures/MapServer).
Public domain. Records were loaded into the service between 2018-10-02 and
2026-11-20 (`LOADDATE`). Each file is a query response saved as downloaded on
2026-12-20, not edited, with 2,000 places at most. Query:
`.../MapServer/4/query` with `where=1=1`,
`outFields=OBJECTID,PERMANENT_IDENTIFIER,NAME,ADDRESS,CITY,STATE,ZIPCODE,LOADDATE`,
`outSR=4326`, `orderByFields=OBJECTID`, `resultRecordCount=2000`,
`f=geojson`, and `resultOffset=0` for the first file, 2000 for the second,
and so on. The service returns the field names in lowercase. Hawaii and DC
have none.

## Community centers

`built_data/osm_community_centres.geojson`: every `amenity=community_centre`
of OpenStreetMap in each state, © OpenStreetMap contributors, available
under the Open Database License (https://www.openstreetmap.org/copyright).
Using this data requires that credit.

The build step asks the Overpass service for each state's, with the area of
its `ISO3166-2` code, and keeps each place once, as one point: a node's own,
or the center of a way or relation. It keeps the state whose answer it came
in, and of its tags only the 6 that the loader reads, since others are email
addresses and phone numbers. A state that neither of Overpass's two servers
answered goes without. Its failed tries are counted in a `.tries` file in the
cache, so it's asked again only once that file is deleted.

Read on 2026-12-20, with OpenStreetMap data as of 2026-12-20, but for
Minnesota and DC, whose answers had the data of 2026-05-31 and 2026-06-01.
Overpass's first server was at capacity that day, and its second gave only
errors, so these 9 states have none: Alabama, Maine, Mississippi, Montana,
New Hampshire, South Dakota, Utah, Wisconsin and Wyoming. About 1 in 5
community centers has no name, and isn't loaded.
