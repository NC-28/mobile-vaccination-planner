#!/usr/bin/env python3
"""
Load the states into the states collection.

raw_data/states.csv gives each state's code, name and location.
Its FIPS code comes from the Census file raw_data/census_states.txt,
whose content is kept exactly as downloaded, matched by state name.

Run from the repo root: python -m states.load
"""
import csv
import os

import data.db_connect as dbc
from geo.points import make_point
from states.query import CODE, FIPS, STATES_COLLECTION

RAW_DATA = os.path.join(os.path.dirname(__file__), 'raw_data')
STATES_CSV = os.path.join(RAW_DATA, 'states.csv')
CENSUS_STATES = os.path.join(RAW_DATA, 'census_states.txt')
# not in the data of the 50 states and DC: Puerto Rico comes later
LATER = ('PR',)


def read_census_fips(file_path=CENSUS_STATES):
    """Return state name -> FIPS code, from the Census state file."""
    # utf-8-sig skips the byte-order mark the Census file starts with.
    with open(file_path, newline='', encoding='utf-8-sig') as census_file:
        return {row['STNAME']: row['STATEFP']
                for row in csv.DictReader(census_file)}


def read_states(file_path=STATES_CSV, census_path=CENSUS_STATES):
    """
    Return one document per row of the states CSV, ready to insert.
    Raises ValueError naming the first row that can't be loaded.
    """
    fips_by_name = read_census_fips(census_path)
    states = []
    with open(file_path, newline='', encoding='utf-8') as csvfile:
        for row in csv.DictReader(csvfile):
            try:
                states.append(_to_doc(row, fips_by_name))
            except (KeyError, ValueError) as err:
                raise ValueError(f'Bad row in {file_path}: {row}') from err
    return states


def read_covered_states():
    """Return the 50 states and DC: every state but those of LATER."""
    return [state for state in read_states() if state[CODE] not in LATER]


def in_states(field, codes):
    """
    A filter for the docs whose field holds the FIPS code of one of the
    states with these codes, such as NY. For None, it's for every doc.
    """
    if codes is None:
        return {}
    fips = {state[CODE]: state[FIPS] for state in read_covered_states()}
    return {field: {'$in': [fips[code] for code in codes]}}


def _to_doc(row, fips_by_name):
    fips = fips_by_name[row['State']]
    return {
        dbc.MONGO_ID: fips,
        CODE: row['Abbrev'],
        'name': row['State'],
        FIPS: fips,
        dbc.LOCATION: make_point(row['Latitude'], row['Longitude']),
    }


def load_states(db=dbc.SE_DB):
    """
    Make the states collection the same as the states from raw_data.
    Returns how many were written and deleted.
    """
    return dbc.load_docs(STATES_COLLECTION, read_states(), db=db)


if __name__ == '__main__':
    load_states()
