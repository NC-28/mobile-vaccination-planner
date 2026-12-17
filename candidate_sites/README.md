# Candidate site code

This directory contains the code and raw data for candidate sites: buildings
that could host a mobile vaccination clinic.

To load: `python -m candidate_sites.load`

## Loading

Each building with a name becomes one site with its name, address, type
(`library`, `college`, `school`, `town_hall` or `community_center`), county
and location. The 49 community centres without a name are skipped.

- County: the one the source names. The USGS and OpenStreetMap files name
  none, and the NYSED files give `NYC CENTRAL OFFICE` for 5 sites, so those
  sites take the county of the nearest census tract. So does a site whose
  named county has no tract within 100 km of it. In these files that fixes
  three wrong NYSED labels: Clinton Community Library in Rhinebeck (labelled
  Clinton), Gorham Free Library (labelled Orange) and Davis College in
  Pottersville (labelled Broome). Smaller label errors near county lines
  can't be told apart from sites that really are in a border county, so
  they're kept as the source gives them.
- Capacity: 250 doses for every site, the "approximately 250 vaccinations/day
  capacity" FEMA's Community Vaccination Centers Playbook (April 23, 2021,
  Appendix A) gives a Type 5 (mobile) clinic:
  https://www.fema.gov/sites/default/files/documents/fema_community-vaccination-centers_playbook_04-23-2021.pdf.
  It assumes one clinic day per site. The clinic's staff, not the building,
  set the number, so it doesn't vary by site type. It is a planning figure,
  not data about the building. FEMA asks for at least 2,500 sq ft; the
  sources give no floor area, so every building is assumed big enough.

## Libraries, colleges and public schools

From the NYS Education Department's schools service, published by
NYS ITS Geospatial Services
(https://nysgeohub.ny.gov/arcgis/rest/services/Education/NYS_Schools/MapServer).
The service gives no update date. Each file is a query response saved as
downloaded on 2026-12-09, renamed, not edited. Only the columns we use were
requested, so administrator names, phones and emails are left out. Every query
used `where=1=1`, `outSR=4326`, `orderByFields=OBJECTID`, `f=geojson` and
`outFields=OBJECTID,SED_CODE,LEGAL_NAME,PHYSADDRLINE1,PHYSCITY,PHYSICALSTATE,PHYSZIPCD5,COUNTY_DESC`.

- `nysed_libraries.geojson`: layer 14, Libraries (762 public libraries).
  `.../MapServer/14/query`, `resultOffset=0`, `resultRecordCount=2000`
- `nysed_colleges.geojson`: layer 8, Colleges (332).
  `.../MapServer/8/query`, `resultOffset=0`, `resultRecordCount=2000`
- `nysed_public_schools_1.geojson`, `_2`, `_3`: layer 1, Public K-12
  (4,391 schools). The service returns at most 2,000 records per query, so
  the layer is in three files: `.../MapServer/1/query` with
  `resultRecordCount=2000` and `resultOffset=0`, `2000` and `4000`.

## Town halls

`usgs_townhalls.geojson`: 1,220 city, town and village halls from the USGS
National Map structures service, layer 4, City/Town Halls
(https://carto.nationalmap.gov/arcgis/rest/services/structures/MapServer).
Public domain. Records were loaded into the service between 2018-10-25 and
2026-08-05 (`LOADDATE`). The query response is saved as downloaded on
2026-12-10, not edited. Query: `.../MapServer/4/query` with
`where=STATE='NY'`,
`outFields=OBJECTID,PERMANENT_IDENTIFIER,NAME,ADDRESS,CITY,STATE,ZIPCODE,LOADDATE`,
`outSR=4326`, `orderByFields=OBJECTID`, `resultOffset=0`,
`resultRecordCount=2000`, `f=geojson`. The service returns the field names in
lowercase. Pavilion Town Hall has a Pennsylvania ZIP code (15225), but its
point is in New York.

## Community centres

`osm_community_centres.geojson`: 584 community centres from OpenStreetMap,
© OpenStreetMap contributors, available under the Open Database License
(https://www.openstreetmap.org/copyright). Using this data requires that
credit.

They come from Geofabrik's New York extract `new-york-261208.osm.pbf`
(https://download.geofabrik.de/north-america/us/new-york.html), OpenStreetMap
data as of 2026-12-08, downloaded on 2026-12-09. Its MD5,
`9ccb0b0154bf09338f63ff51ce48ced7`, matched Geofabrik's. The extract is
500 MB, so it isn't kept. `extract_community_centres.py` keeps every
`amenity=community_centre` as one point, with the 6 tags the loader reads, its
name and address, unchanged. It leaves out the other 150, since some of them are
email addresses, phone and fax numbers:

    pip install osmium  # pyosmium 4.3.2 was used; the project doesn't need it
    python extract_community_centres.py new-york-261208.osm.pbf osm_community_centres.geojson

At first it kept every tag, and gave that file byte for byte when run again on
the same extract. On 2026-12-16 the other tags were taken out of the file, with
the script's own `feature`, since the extract was gone.

The extract reaches a little past the state line. Every site is inside New
York's bounding box. The only out-of-state ZIP code is Fishers Island Community
Center's (06390, Connecticut), and Fishers Island is in New York. 225 sites have
no ZIP code to check.
