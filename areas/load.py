#!/usr/bin/env python3
"""
Load census tracts into the areas collection.

raw_data/ holds the Census 2020 Centers of Population tract file of every
state and DC, with its content kept exactly as downloaded, named
census_tracts_<state>.txt, such as census_tracts_ny.txt. Only the states in
states_on.txt are loaded, so that list turns a state on or off.

Run from the repo root: python -m areas.load
"""
import collections
import csv
import os

import data.db_connect as dbc
from areas.query import (AREAS_COLLECTION, COUNTY_FIPS, GEOID,
                         TARGET_POPULATION)
from geo.points import make_point

RAW_DATA = os.path.join(os.path.dirname(__file__), 'raw_data')
STATES_ON = os.path.join(os.path.dirname(__file__), 'states_on.txt')
# the states whose files the loaders' tests read, for their special cases:
# planning regions, very wide counties, a city and a county of one name, one
# county
TEST_STATES = ('NY', 'CT', 'NV', 'MD', 'DC')

NO_FILE = 'There is no area file for'


def tract_file(code):
    """Return the path of the tract file of the state with this code."""
    return os.path.join(RAW_DATA, f'census_tracts_{code.lower()}.txt')


def read_states_on():
    """
    Return the state codes in STATES_ON, one on each line.
    Raises ValueError naming a code that has no tract file.
    """
    with open(STATES_ON, encoding='utf-8') as states_file:
        codes = states_file.read().split()
    for code in codes:
        if not os.path.isfile(tract_file(code)):
            raise ValueError(f'{NO_FILE} {code} in {STATES_ON}')
    return codes


def read_areas(file_paths=None):
    """
    Return one document per tract in the Census files, ready to insert: by
    default those of the states that are on.
    Raises ValueError naming the first row that can't be loaded.
    """
    if file_paths is None:
        file_paths = [tract_file(code) for code in read_states_on()]
    areas = []
    for file_path in file_paths:
        # utf-8-sig skips the byte-order mark the Census files start with.
        with open(file_path, newline='', encoding='utf-8-sig') as census_file:
            for row in csv.DictReader(census_file):
                try:
                    areas.append(_to_doc(row))
                except (KeyError, ValueError) as err:
                    raise ValueError(
                        f'Bad row in {file_path}: {row}') from err
    return areas


def _to_doc(row):
    county_fips = row['STATEFP'] + row['COUNTYFP']
    geoid = county_fips + row['TRACTCE']
    population = int(row['POPULATION'])
    return {
        dbc.MONGO_ID: geoid,
        GEOID: geoid,
        'name': tract_name(row['TRACTCE']),
        'state_fips': row['STATEFP'],
        COUNTY_FIPS: county_fips,
        'population': population,
        # Campaigns aim to reach everyone; see docs/data/geospatial_design.md.
        TARGET_POPULATION: population,
        dbc.LOCATION: make_point(row['LATITUDE'], row['LONGITUDE']),
    }


def points_by_county(areas):
    """{county FIPS: the locations of its areas}, for these areas."""
    points = collections.defaultdict(list)
    for area in areas:
        points[area[COUNTY_FIPS]].append(area[dbc.LOCATION])
    return points


def tract_name(tract_code):
    """
    Return the Census name for a 6-digit tract code, whose last two digits
    are decimals: '000100' is Census Tract 1, '010101' is Census Tract 101.01.
    """
    whole, decimals = int(tract_code[:4]), tract_code[4:]
    suffix = '' if decimals == '00' else f'.{decimals}'
    return f'Census Tract {whole}{suffix}'


def load_areas(db=dbc.SE_DB):
    """
    Make the areas collection the same as the tracts of the states that are
    on, so turning a state off deletes its areas.
    Returns how many were written and deleted.
    """
    return dbc.load_docs(AREAS_COLLECTION, read_areas(), db=db,
                         index=COUNTY_FIPS)


if __name__ == '__main__':
    load_areas()
