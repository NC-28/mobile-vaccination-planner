# Files, database and refreshes

Where the data is kept, from the download to the database, and how it stays up to date.

```mermaid
flowchart LR
    W["Sources<br/>on the web"] --> B["Build step<br/>on your computer"]
    X["Corrections<br/>by hand"] --> B
    B --> Q{"Checks"}
    Q -->|pass| F["Files in raw_data/<br/>in the repo"]
    F --> L["make load_data"]
    S["States that are on"] --> L
    L --> D[("MongoDB")]
```

## The build step is new

Today, the loaders read the downloaded files directly. That can't work for the
pharmacies: their two sources are 1.1 and 2.3 GB, name people, and have no
coordinates. So a step goes in between that reads the sources and writes one small
file.

- It runs on your computer when the data is refreshed, never on Vercel and never as
  part of `make load_data`.
- It needs the internet. The loaders still don't.
- It reads the big files as a stream, without saving them. The registry took under 2
  minutes.
- It can be stopped and run again, since it keeps every address it has looked up.
- It's in the repo, so anyone can build the same file.

There's one for the pharmacies, and a small one for each other source that isn't kept
as downloaded.

## Files in the repo

| File | Size | Kept as downloaded? |
| --- | --- | --- |
| `areas/raw_data/census_tracts_<code>.txt`, 51 of them | 3.6 MB | Yes |
| `vaccination_sites/built_data/pharmacies.csv` | about 8 MB | No: built, see below |
| `candidate_sites/raw_data/nces_public_schools.txt` | 22 MB | Yes |
| `candidate_sites/built_data/nces_online_schools.csv` | under 0.1 MB | No: only the IDs of the 1,223 online schools |
| `candidate_sites/raw_data/nces_colleges.txt` | 1.4 MB | Yes |
| `candidate_sites/built_data/nces_college_types.csv` | 0.1 MB | No: only the 4 columns used. The original names administrators |
| `candidate_sites/built_data/imls_libraries.csv` | about 2.5 MB | No: only the 12 columns used. The original has phone numbers |
| `candidate_sites/raw_data/usgs_townhalls_<n>.geojson`, about 11 of them | about 7 MB | Yes: the service's answers, 2,000 places each |
| `candidate_sites/built_data/osm_community_centres.geojson` | about 4 MB | No: only the 6 tags used, as today |
| `data/corrections.csv` | small | Written by hand |
| **Together** | **about 50 MB** | Today: 3.5 MB |

GitHub refuses files over 100 MB, so all of these are fine. They replace New York's
own files (`nysed_*.geojson` and `medicaid_pharmacies.csv`).

Files in `raw_data/` stay exactly as downloaded, as before. What's made from a
download, because the original is too big or names people, goes into `built_data/`
next to it, with the code that makes it in the package. Each package's README keeps
saying where its files come from, which version, and when, and for a built file also
how.

### The pharmacy file

One row for each pharmacy, sorted by ID, so that git shows what a refresh changed.

| Column | What |
| --- | --- |
| `npi` | The provider ID |
| `name` | The shop name, or else the legal name |
| `street`, `city`, `state`, `zip` | The address |
| `county_fips` | The county that it's in |
| `latitude`, `longitude` | Empty if none were found |
| `located_by` | `census`, `supplier_list`, `openstreetmap`, `geocodio` or `by_hand` |
| `unsure` | Set if two tools disagree and nothing decided it |
| `apart_km` | How far apart the Census and the supplier list put it, to 0.1 km. Empty unless both found it |

Rows without coordinates stay in the file, so that they can be counted and looked up
next time. The loader skips and counts them, as it already does with rows it can't use.

Positions from OpenStreetMap are under its license, and `located_by` says which ones
those are. The README already has the credit that it asks for.

### Corrections

A fix that's made by hand has to survive the next refresh, so it never goes into a
built file directly. It goes into a short list that the build step reads last:

| Column | Example |
| --- | --- |
| `source`, `source_id` | `npi`, the provider ID |
| `change` | `move`, or `leave out` |
| `latitude`, `longitude` | The right position |
| `why` | "On the store's website" |
| `date` | When it was checked |

## Database

The collections and records stay as they are. Only their number changes. Measured on
2026-12-17 with records of the whole country in a throwaway database:

| Collection | Today | Whole country | Size |
| --- | --- | --- | --- |
| `areas` | 5,411 | 84,414 | 19 MB |
| `vaccination_sites` | 4,208 | about 56,000 | 14 MB |
| `candidate_sites` | 7,240 | about 154,000 | 41 MB |
| Indexes | | | 11 MB |
| **Together** | **5.5 MB** | | **about 85 MB** |

### Will it fit the free plan

| Limit of MongoDB's free plan | Needed |
| --- | --- |
| 512 MB of storage | About 85 MB, so 17% |
| 10 GB in and out in 7 days | A plan for Los Angeles reads about 2.5 MB, so there's room for thousands a week |
| 100 operations a second | A plan needs about a dozen |
| Paused after 30 days without a connection | Same as today. The site then has no data until someone resumes it |

### Indexes

New: one on `county_fips` for `areas`, `vaccination_sites` and `candidate_sites`.
Almost every request looks up one county, and today that reads the whole collection.
That's fine for one state, but not for 51:

| Looking up | Without | With |
| --- | --- | --- |
| Broome's areas | 30 ms | 0.6 ms |
| Broome's candidate sites | 99 ms | 1.4 ms |
| Los Angeles's candidate sites | 154 ms | 18 ms |
| Which counties have areas (the campaign form) | 51 ms | 9 ms |

These were measured with a local database. The free cloud one is shared and slower.
The three indexes take 3 MB. The location indexes stay.

## Loading

`make load_data` already does the right thing at this size: it compares what's there
with the files and writes only what differs. Tested with the app's own function:
loading everything for the first time took 9 seconds, and again without changes 5, with
460 MB of memory. The cloud database will take longer, which hasn't been tried.

The order stays: states, counties, areas, pharmacies, candidate sites. What people have
added stays too.

**Load into a local database first, always.** The `.env` file points to the live
database, and `make load_data CLOUD_MONGO=1` changes it at once.

## Turning a state on

1. Its pharmacies and candidate sites are in the database already, since those are
   loaded for the whole country.
2. It passes the [checks](checks.md).
3. Add it to the list of states that are on, and run `make load_data`. Its areas are
   loaded, and the app offers its counties.

## Refreshes

| What | How often | When |
| --- | --- | --- |
| Pharmacies | Every 3 months | January, April, July, October |
| Schools, colleges, libraries, town halls, community centers | Once a year | January, after the Education Department's December release |
| Areas | Never, until the 2030 Census | |

For each one: build, run the checks, look at what changed in git, commit, load locally,
then load the live database. Nothing of this runs by itself, as today.

## Going back

The files in git are the truth. To undo a bad refresh, take back the commit and run
`make load_data` again: it puts the database back to the earlier files. Saved plans keep
working either way, since they store the name, address and location of their sites.
