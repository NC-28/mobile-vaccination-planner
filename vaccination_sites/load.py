#!/usr/bin/env python3
"""
Load pharmacies into the vaccination_sites collection.

built_data/pharmacies.csv holds the open pharmacies of the 50 states and DC,
most with their position and county. vaccination_sites/build.py makes it, and
README.md says from what. Every state's pharmacies are loaded, also while
the state is off, since an area near a state line needs those across it.
Rows that can't be used are skipped and counted by reason. The sites that
people added stay as they are.

Run from the repo root: python -m vaccination_sites.load
"""
import collections
import csv

import areas.load as areas_load
import counties.query as counties_qry
import data.db_connect as dbc
import states.query as states_qry
import vaccination_sites.build as build
import vaccination_sites.query as qry
from counties.load import read_counties
from counties.query import MAX_KM_FROM_COUNTY
from geo.points import make_point
from security.owners import owned_by
from states.load import in_states, read_covered_states

DEFAULT_CAPACITY = 100  # the optimizer doesn't use it

# Why a row is skipped
NO_COORDINATES = 'no coordinates'
BAD_LOCATION = (f'invalid, in no county, or over {MAX_KM_FROM_COUNTY} km '
                'from its county')


def read_sites(file_path=build.BUILT_FILE, codes=None):
    """
    Return (sites, skipped): a document for each usable row of the states
    with these codes, by default every state, and a (reason, row) pair for
    each skipped row.
    """
    counties = {county[counties_qry.FIPS]: county
                for county in read_counties()}
    with open(file_path, newline='', encoding=build.ENCODING) as csvfile:
        rows = [row for row in csv.DictReader(csvfile)
                if codes is None or row[build.STATE_CODE] in codes]
    # the areas of the states that the file's counties are in
    in_file = {counties[row[build.COUNTY]][counties_qry.STATE_FIPS]
               for row in rows if row[build.COUNTY] in counties}
    area_points = areas_load.points_by_county(areas_load.read_areas(
        [areas_load.tract_file(state[states_qry.CODE])
         for state in read_covered_states()
         if state[states_qry.FIPS] in in_file]))

    sites, skipped = [], []
    for row in rows:
        site, reason = _to_doc(row, counties, area_points)
        if site:
            sites.append(site)
        else:
            skipped.append((reason, row))
    return sites, skipped


def _to_doc(row, counties, area_points):
    """Return (site, None), or (None, reason) if the row is skipped."""
    if not row[build.LATITUDE] and not row[build.LONGITUDE]:
        return None, NO_COORDINATES
    county = counties.get(row[build.COUNTY])
    try:
        location = make_point(row[build.LATITUDE], row[build.LONGITUDE])
    except ValueError:
        return None, BAD_LOCATION
    if not county or not qry.near_county(location, county,
                                         area_points[row[build.COUNTY]]):
        return None, BAD_LOCATION
    return {
        qry.NAME: row[build.NAME],
        qry.ADDRESS: (f'{row[build.STREET_NAME]}, {row[build.TOWN]}, '
                      f'{row[build.STATE_CODE]} {row[build.ZIP_CODE]}'),
        qry.STATE_FIPS: county[counties_qry.STATE_FIPS],
        qry.COUNTY_FIPS: county[counties_qry.FIPS],
        dbc.LOCATION: location,
        qry.CAPACITY: DEFAULT_CAPACITY,
        qry.ACTIVE: True,
    }, None


def load_sites(db=dbc.SE_DB, file_path=build.BUILT_FILE, codes=None):
    """
    Make the sites in the vaccination_sites collection that nobody owns the
    same as the usable pharmacies of the file in the states with these
    codes, by default every state. With codes, other states' sites stay as
    they are.
    Returns the skipped (reason, row) pairs.
    """
    sites, skipped = read_sites(file_path, codes)
    dbc.load_docs(qry.SITES_COLLECTION, sites,
                  {**owned_by(None), **in_states(qry.STATE_FIPS, codes)},
                  db=db, index=qry.COUNTY_FIPS)
    return skipped


def main():
    for reason, n in collections.Counter(r for r, _ in load_sites()).items():
        print(f'Skipped {n}: {reason}')


if __name__ == '__main__':
    main()
