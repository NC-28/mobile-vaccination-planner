# Sources

Every source the plan uses, where its newest version is, and what could replace
it. All are free. Everything here was checked on 2026-12-17.

How each source is turned into records is in [areas.md](areas.md),
[pharmacies.md](pharmacies.md), [coordinates.md](coordinates.md) and
[candidate_sites.md](candidate_sites.md).

## At a glance

| Data | Source | As of | Updated |
| --- | --- | --- | --- |
| States, counties, areas | Census Bureau, Centers of Population | April 2020 | Every ten years |
| Which pharmacies are open | Medicare, drug plan networks | November 2026 | Monthly |
| Pharmacy names, addresses and types | Federal provider registry (NPPES) | December 14, 2026 | Monthly, with weekly additions |
| Pharmacy coordinates | Census Geocoder, then Medicare's supplier list, then OpenStreetMap | December 2026 | Continuously |
| Public schools | Education Department (NCES) | 2025-26 school year | Yearly, in December |
| Colleges | Education Department (NCES) | 2025-26 | Yearly, in September |
| Libraries | Institute of Museum and Library Services | 2024 survey | Yearly, in summer |
| Town halls | USGS National Map | Added 2018 to 2026, 80% of them before 2022 | Continuously |
| Community centers | OpenStreetMap | December 16, 2026 | Daily |

## Areas, counties and states

**Census Bureau, 2020 Centers of Population.** Public domain.

| | |
| --- | --- |
| Page | https://www.census.gov/geographies/reference-files/2020/geo/2020-centers-population.html |
| Files | `https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR<state FIPS>.txt`, one for each state |
| Which exist | The 50 states, DC and Puerto Rico. There are none for Guam, American Samoa, the Northern Marianas and the US Virgin Islands |
| Format | Comma-separated, with a header row. UTF-8 with a byte-order mark |
| Columns | `STATEFP`, `COUNTYFP`, `TRACTCE`, `POPULATION`, `LATITUDE`, `LONGITUDE` |
| Size | 3.6 MB for all 52 |

The app already has the state and county files for the whole country, and New
York's area file from this same source.

**If it fails:** it can't change or go out of date before the 2030 Census, and the
files are kept in the repo. The Census also publishes yearly estimates by area
(the American Community Survey, newest 2020 to 2024, released January 2026).
They're newer, but estimates from a sample.

## Pharmacies

### Which ones are open: Medicare's drug plan networks

**Centers for Medicare & Medicaid Services (CMS), "Monthly Prescription Drug Plan
Formulary and Pharmacy Network Information".** Public.

| | |
| --- | --- |
| Page | https://data.cms.gov/provider-summary-by-type-of-service/medicare-part-d-prescribers/monthly-prescription-drug-plan-formulary-and-pharmacy-network-information |
| Newest version | The address changes every month. CMS's catalog, https://data.cms.gov/data.json, lists every version with its date and address. Take the newest with this title |
| Checked version | `2027_20261118.zip`, published November 19, 2026. The name has the plan year, then the date |
| Size | 2.3 GB. Only the six `pharmacy networks file ... part N.zip` inside are needed |
| Format | A zip in the zip, then text separated by `\|`, with a header row. One row for each plan and pharmacy |
| Columns used | `PHARMACY_NUMBER` (`10` and then the 10-digit provider ID), `PHARMACY_ZIPCODE`, `PHARMACY_RETAIL` (`Y` or `N`) |
| Documentation | [Methodology](https://data.cms.gov/sites/default/files/2026-10/Methodology-PUF-2027.pdf), [record layout](https://data.cms.gov/sites/default/files/2023-12/adc0c0e2-7aec-41b0-9bf7-351c57440a08/PUFRecordLayout-2024.pdf) |

It's made from the data behind Medicare's public Plan Finder, where the plans'
pharmacies are updated every two weeks.

The plans repeat each other, so the whole file isn't needed. Each part can be read
from its start, since the server sends any range of bytes:

| Read from each of the six parts | Different retail pharmacies |
| --- | --- |
| First 2.5 MB | 67,501 |
| First 8 MB | 67,848 |

So 8 MB of each is enough: over three times as much only added 0.5%.

### Names, addresses and types: the federal provider registry

**CMS, National Plan and Provider Enumeration System (NPPES).** Public.

| | |
| --- | --- |
| Page | https://download.cms.gov/nppes/NPI_Files.html |
| Newest version | The monthly "Full Replacement" file, version 2. December's is `NPPES_Data_Dissemination_December_2026_V2.zip` |
| Size | 1.1 GB. Its main file is 11.9 GB unzipped, with 10 million providers and 330 columns |
| Reading it | As a stream, keeping only the rows whose ID is in the drug plan file. That took under 2 minutes and found all 67,848 |

Columns used from `npidata_pfile_*.csv`:

| Column | For |
| --- | --- |
| `NPI` | The ID that joins the two files |
| `Entity Type Code` | `2` is an organization, `1` a person |
| `Provider Organization Name (Legal Business Name)` | The name, if there's no shop name |
| `Provider First Line Business Practice Location Address`, and the city, state and postal code of the same address | Where it is. The mailing address is often the chain's head office: never use that one. The second line, such as a suite, isn't used: the street is one field, and the lookups go by the first line |
| `Healthcare Provider Taxonomy Code_1` to `_15`, with `Healthcare Provider Primary Taxonomy Switch_1` to `_15` | What kind of pharmacy it is |
| `NPI Deactivation Date`, `NPI Reactivation Date` | Leave out the deactivated ones |

The shop names are in `othername_pfile_*.csv` in the same zip (`NPI`,
`Provider Other Organization Name`, `Provider Other Organization Name Type Code`, and
`Created Date`, which says which shop name is the newest).
In the main file, that column only says `<UNAVAIL>`.

**Don't use its lookup service for this.** `npiregistry.cms.hhs.gov/api` is fine for
checking a single pharmacy, but it started refusing after about 5,000 lookups.

**Why not the registry alone:** owners have to report changes themselves,
[within 30 days](https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-162/subpart-D/section-162.410),
and many don't. It still lists 847 New York pharmacies of Rite Aid or its
older Eckerd name as active, though that chain closed all its stores in 2025.

**If one of the two fails:** Medicare's supplier list, below. It's as recent and has
coordinates, but only about 70% as many pharmacies.

### Coordinates

| Tool | Address | Limits |
| --- | --- | --- |
| **Census Geocoder** | `https://geocoding.geo.census.gov/geocoder/geographies/addressbatch` ([documentation](https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html)) | 10,000 addresses for each file. No key, account or cost |
| **Medicare's supplier list** (CMS, "Medical Equipment Suppliers", dataset `ct36-nrcq`) | `https://data.cms.gov/provider-data/api/1/datastore/query/ct36-nrcq/0` ([page](https://data.cms.gov/provider-data/dataset/ct36-nrcq)) | 1,000 rows for each request. 56,629 suppliers on December 13, 2026, 40,592 of them pharmacies |
| **OpenStreetMap's search** (Nominatim) | `https://nominatim.openstreetmap.org/search` ([rules](https://operations.osmfoundation.org/policies/nominatim/)) | One search a second, and 4 a minute for a script that runs longer than a day. Bulk use isn't encouraged, results have to be kept, and OpenStreetMap credited. So it's only for what's left over |

**Census Geocoder.** Send a form with three fields: `addressFile`, a CSV file without a
header row (ID, street, city, state, ZIP code), `benchmark` with `Public_AR_Current`, and
`vintage` with `Census2020_Current`. The answer is a CSV file too, also without a header:

| Column | What |
| --- | --- |
| 1, 2 | The ID, and the address as it was sent |
| 3 | `Match`, `No_Match` or `Tie`. Only a match has the other columns |
| 4, 5 | `Exact` or `Non_Exact`, and the address it matched |
| 6 | Longitude and latitude, separated by a comma |
| 7, 8 | Its ID for the street, and the side |
| 9, 10, 11, 12 | The codes of the state (2 digits), county (3), tract (6) and block (4) |

**Supplier list.** Pharmacies are the rows with "Pharmacy" in `specialitieslist`. The other
columns needed are `practiceaddress1`, `practicezip9code`, `latitude` and `longitude`. The
service refused some made-up `User-Agent` names with a 403, but not the standard one of
Python's `urllib`.

**If the Census Geocoder fails:** [Geocodio](https://www.geocod.io/pricing/) looks up
2,500 addresses a day for free. It needs an account but no card, and results may be
kept.

**Not these,** since their free results may not be kept: Google (30 days at most),
Mapbox, and LocationIQ (48 hours). OpenCage's free plan is only for testing.

## Candidate sites

### Public schools

**National Center for Education Statistics (NCES), EDGE school locations.** Public
domain.

| | |
| --- | --- |
| Page | https://nces.ed.gov/programs/edge/Geographic/SchoolLocations |
| File | https://nces.ed.gov/programs/edge/data/EDGE_GEOCODE_PUBLICSCH_2526.zip, published December 11, 2026 |
| Size | 30 MB. Only the `.TXT` inside is needed, 22 MB |
| Format | Separated by `\|`, **without a header row**. UTF-8 |
| Columns, in order | `NCESSCH`, `LEAID`, `NAME`, `OPSTFIPS`, `STREET`, `CITY`, `STATE`, `ZIP`, `STFIP`, `CNTY`, `NMCNTY`, `LOCALE`, `LAT`, `LON`, `CBSA`, `NMCBSA`, `CBSATYPE`, `CSA`, `NMCSA`, `CD`, `SLDL`, `SLDU`, `SCHOOLYEAR` |

Which schools are online only is in another NCES file, the school characteristics
(`VIRTUAL`, `SCHOOL_TYPE_TEXT` and `SY_STATUS_TEXT`, joined by `NCESSCH`):
`https://nces.ed.gov/opengis/rest/services/K12_School_Locations/EDGE_ADMINDATA_PUBLICSCH_2425/MapServer/1`.
Its newest year is 2024-25.

**If it fails:** last year's file from the same page, or the schools layer of the
USGS service below.

### Colleges

**NCES, EDGE postsecondary locations.** Public domain.

| | |
| --- | --- |
| File | https://nces.ed.gov/programs/edge/data/EDGE_GEOCODE_POSTSECSCH_2526.zip, published September 25, 2026. The `.TXT` inside is 1.4 MB |
| Format | As the schools, without a header row |
| Columns, in order | `UNITID`, `NAME`, `STREET`, `CITY`, `STATE`, `ZIP`, `STFIP`, `CNTY`, `NMCNTY`, `LOCALE`, `LAT`, `LON`, and then as the schools |

What kind of college each one is comes from NCES's directory,
https://nces.ed.gov/ipeds/datacenter/data/HD2024.zip (`UNITID`, `DEGGRANT`,
`SECTOR`, `CYACTIVE`). The directory for 2025 isn't out yet.

**If it fails:** the colleges layer (21) of the USGS service below, with 5,276 places.

### Libraries

**Institute of Museum and Library Services, Public Libraries Survey 2024.** Public
domain.

| | |
| --- | --- |
| Page | https://www.imls.gov/research-evaluation/surveys/public-libraries-survey-pls |
| File | https://www.imls.gov/sites/default/files/2026-06/pls_fy2024_csv.zip, 3 MB. Only `pls_fy24_outlet_pud24i.csv` inside is needed, with one row for each library building |
| Format | Comma-separated, with a header row. Windows-1252 |
| Columns used | `STABR`, `FSCSKEY`, `FSCS_SEQ`, `LIBNAME`, `ADDRESS`, `CITY`, `ZIP`, `C_OUT_TY`, `STATSTRU`, `LONGITUD`, `LATITUDE`, `CENTRACT` |
| Documentation | [User's guide](https://www.imls.gov/sites/default/files/2026-06/PublicLibrariesSurvey_FiscalYear2024_DataDocumentationandUsersGuide.pdf) |

The file also has each library's floor area (`SQ_FEET`). FEMA asks for at least
2,500 square feet for a clinic, so this could be used later.

**If it fails:** libraries on OpenStreetMap, 19,336 in the US.

### Town halls

**USGS, The National Map, structures service, layer 4.** Public domain. The app
already uses it for New York.

| | |
| --- | --- |
| Service | https://carto.nationalmap.gov/arcgis/rest/services/structures/MapServer/4 |
| Format | GeoJSON, at most 2,000 places for each request. 20,545 in all |
| Columns used | `PERMANENT_IDENTIFIER`, `NAME`, `ADDRESS`, `CITY`, `STATE`, `ZIPCODE`, `LOADDATE` |

**If it fails:** town halls on OpenStreetMap, 13,660 in the US.

### Community centers

**OpenStreetMap, places tagged `amenity=community_centre`.** © OpenStreetMap
contributors, Open Database License. The app already uses it for New York, and
already shows the credit the license asks for.

| | |
| --- | --- |
| By state | The Overpass service, https://overpass-api.de/api/interpreter. A state is a small answer: Connecticut's 181 places are 72 KB. But it's often overloaded: two of three tries failed, so it needs retries |
| Or | Its second server, https://overpass.private.coffee/api/interpreter, with the same query. The state extracts of [Geofabrik](https://download.geofabrik.de/north-america/us.html) aren't used: they're 12.3 GB for the whole country, and reading them needs a package that the project doesn't install |

**If it fails:** leave this kind out. It's 9% of the candidate sites.

## Official lists, to check against

These are never loaded, and don't go into the repo. They only show how good the pharmacy
list is ([checks.md](checks.md)). Download them when a state is checked.

| State | List | Compare by | Only these rows |
| --- | --- | --- | --- |
| New York | [Medicaid Enrolled Provider Listing](https://health.data.ny.gov/d/keti-qx5t), weekly. Today's source for the app | Provider ID | `profession_or_service` is `PHARMACY`, without Rite Aid |
| Connecticut | [Active pharmacies](https://data.ct.gov/d/jya5-4jmc), daily | House number and ZIP code | All |
| Texas | [Pharmacy list of the State Board](https://www.pharmacy.texas.gov/dbsearch/tables.asp), daily | House number and ZIP code | `LIC_STATUS` is `Active`, `STATE` is `TX`, `CLASS` is `Community Pharmacy`, and `CLOSED DOOR` isn't `Y` |
| Delaware | [Professional licenses](https://data.delaware.gov/d/pjnv-eaih), daily | How many in each ZIP code, since it has no street | `license_type` is `Pharmacy - Retail`, `license_status` is `Active`, and `state` is `DE` |
| The whole country | The [pharmacy count](https://www.pcmanet.org/the-state-of-the-pharmacy-market/) from the industry's own directory (NCPDP) | The total for 2026 | Chains and independents together |

Others to look at when their state is prepared: [Ohio's
roster](https://www.pharmacy.ohio.gov/licensing/rosterrequests) (Excel, but it has no
type that only means pharmacies), and Florida's and California's license portals. North
Carolina's costs $75. [Colorado's](https://data.colorado.gov/d/7s5z-vewr) was tried and
doesn't help: it only has the ZIP code of the mailing address, and one type for every
place that hands out medicine.

## Looked at and not used

| Source | Why not |
| --- | --- |
| CDC's list of vaccinating providers (Vaccines.gov) | Not updated since July 2024. It had only 21% of Connecticut's pharmacies |
| Pharmacies on OpenStreetMap | Only 20,640 in the US, about a third |
| Overture Maps places | Free, monthly and with coordinates, but its own documentation warns of duplicates and "a high junk rate". Not tested |
| HIFLD, the government's old infrastructure data | Its open data site is gone |

## What never goes into the repo

The repo is public, and some of these files name people. Keep only the columns
listed above, and never:

- phone and fax numbers, email addresses
- the registry's officials, and providers that are a person (`Entity Type Code` 1)
- the college directory's administrators
- the pharmacists in Texas's list

The two big pharmacy files stay out because of their size too.
[storage.md](storage.md) says what's kept instead.
