"""
Expected values come from the raw files themselves, so these tests check
the loader against its sources rather than against copied numbers.
"""
import csv

import pytest

import data.db_connect as dbc
import states.load as load
from geo.points import to_lat_lon

FIELD = 'state_fips'  # any field that holds a state's FIPS code


def read_rows(path, encoding='utf-8'):
    with open(path, newline='', encoding=encoding) as f:
        return list(csv.DictReader(f))


@pytest.fixture
def csv_rows():
    return read_rows(load.STATES_CSV)


def test_the_covered_states_are_all_but_puerto_rico(csv_rows):
    assert sorted(d['code'] for d in load.read_covered_states()) == sorted(
        row['Abbrev'] for row in csv_rows if row['State'] != 'Puerto Rico')


def test_every_state_gets_its_census_fips(csv_rows):
    census = read_rows(load.CENSUS_STATES, encoding='utf-8-sig')
    census_fips = {row['STNAME']: row['STATEFP'] for row in census}
    docs = load.read_states()
    assert {d['name']: d['fips'] for d in docs} == {
        row['State']: census_fips[row['State']] for row in csv_rows}
    assert all(d[dbc.MONGO_ID] == d['fips'] for d in docs)


def test_location_is_the_csv_point(csv_rows):
    locations = {d['name']: d[dbc.LOCATION] for d in load.read_states()}
    for row in csv_rows:
        assert to_lat_lon(locations[row['State']]) == (
            float(row['Latitude']), float(row['Longitude']))


def test_state_missing_from_census_stops_the_load(tmp_path, csv_rows):
    row = dict(csv_rows[0], State='Not a state')
    path = tmp_path / 'states.csv'
    with open(path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=row)
        writer.writeheader()
        writer.writerow(row)
    with pytest.raises(ValueError, match='Bad row'):
        load.read_states(path)


def test_in_states_finds_the_docs_of_those_states(csv_rows):
    """By their FIPS codes, from the Census file; for None, every doc."""
    census = read_rows(load.CENSUS_STATES, encoding='utf-8-sig')
    census_fips = {row['STNAME']: row['STATEFP'] for row in census}
    few = csv_rows[:3]
    assert load.in_states(FIELD, [row['Abbrev'] for row in few]) == {
        FIELD: {'$in': [census_fips[row['State']] for row in few]}}
    assert load.in_states(FIELD, None) == {}
