"""
Expected values come from the Census files themselves, so these tests check
the loader against its sources rather than against copied numbers. They read
the files of a few states, TEST_STATES: make check_data checks every state.
"""
import csv

import pytest

import areas.load as load
import areas.query as qry
import data.db_connect as dbc
from geo.points import to_lat_lon


def file_rows(code):
    with open(load.tract_file(code), newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def file_geoids(*codes):
    return sorted(row['STATEFP'] + row['COUNTYFP'] + row['TRACTCE']
                  for code in codes for row in file_rows(code))


def stored_geoids():
    return sorted(area[qry.GEOID]
                  for area in dbc.read(qry.AREAS_COLLECTION, db=dbc.TEST_DB))


@pytest.fixture
def states_on(monkeypatch, tmp_path):
    """Turn on the states given, in a list of the test's own."""
    path = tmp_path / 'states_on.txt'
    monkeypatch.setattr(load, 'STATES_ON', str(path))
    yield lambda *codes: path.write_text('\n'.join(codes) + '\n',
                                         encoding='utf-8')
    dbc.drop(qry.AREAS_COLLECTION, db=dbc.TEST_DB)


@pytest.mark.parametrize('code', load.TEST_STATES)
def test_reading_a_state_gives_the_rows_of_its_file(code):
    rows = file_rows(code)
    areas = {a['geoid']: a for a in load.read_areas([load.tract_file(code)])}
    assert len(areas) == len(rows)
    for row in rows:
        county_fips = row['STATEFP'] + row['COUNTYFP']
        area = areas[county_fips + row['TRACTCE']]
        assert area[dbc.MONGO_ID] == area['geoid']
        assert area['state_fips'] == row['STATEFP']
        assert area['county_fips'] == county_fips
        assert area['population'] == int(row['POPULATION'])
        assert area['target_population'] == area['population']
        assert to_lat_lon(area[dbc.LOCATION]) == (
            float(row['LATITUDE']), float(row['LONGITUDE']))


def test_only_the_states_that_are_on_are_loaded(states_on):
    states_on('NY', 'CT')
    load.load_areas(db=dbc.TEST_DB)
    assert stored_geoids() == file_geoids('NY', 'CT')


def test_turning_a_state_off_deletes_its_areas(states_on):
    states_on('NY', 'CT')
    load.load_areas(db=dbc.TEST_DB)
    states_on('NY')
    load.load_areas(db=dbc.TEST_DB)
    assert stored_geoids() == file_geoids('NY')


def test_a_code_without_a_file_is_refused(states_on):
    states_on('NY', 'PR')
    with pytest.raises(ValueError, match=f'{load.NO_FILE} PR'):
        load.load_areas(db=dbc.TEST_DB)
    assert stored_geoids() == []
