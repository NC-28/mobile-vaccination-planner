"""
Expected values come from the built pharmacy file, the Census files and
MongoDB, so these tests check the loader against its sources rather than
against copied numbers. They read the rows of the states of TEST_STATES.
"""
from collections import Counter

import pytest

import areas.load as areas_load
import areas.query as areas_qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import states.load as states_load
import states.query as states_qry
import vaccination_sites.build as build
import vaccination_sites.load as load
import vaccination_sites.query as qry
from data.checks import check_fields
from geo.distance import within_km
from geo.points import to_lat_lon
from security.security import OWNER


@pytest.fixture(scope='module')
def read_result(few_states_file):
    return load.read_sites(few_states_file)


def test_every_row_with_coordinates_is_a_site(file_rows, read_result):
    """With its name, address, county and point, and its county's state."""
    state_fips = {county[counties_qry.FIPS]: county[counties_qry.STATE_FIPS]
                  for county in counties_load.read_counties()}
    expected = Counter(
        (row[build.NAME],
         f'{row[build.STREET_NAME]}, {row[build.TOWN]}, '
         f'{row[build.STATE_CODE]} {row[build.ZIP_CODE]}',
         state_fips[row[build.COUNTY]], row[build.COUNTY],
         float(row[build.LATITUDE]), float(row[build.LONGITUDE]))
        for row in file_rows if row[build.LATITUDE])
    found = Counter(
        (site[qry.NAME], site[qry.ADDRESS], site[qry.STATE_FIPS],
         site[qry.COUNTY_FIPS], *to_lat_lon(site[dbc.LOCATION]))
        for site in read_result[0])
    assert found == expected


def test_only_rows_without_coordinates_are_skipped(file_rows, read_result):
    assert read_result[1] == [(load.NO_COORDINATES, row) for row in file_rows
                              if not row[build.LATITUDE]]


@pytest.mark.parametrize('change', [
    {build.LONGITUDE: ''},
    {build.COUNTY: '36999'},
], ids=['one coordinate', 'no such county'])
def test_a_row_that_cannot_be_used_is_skipped(file_rows, change,
                                              pharmacy_file):
    row = {**next(row for row in file_rows if row[build.LATITUDE]), **change}
    assert load.read_sites(pharmacy_file([row])) == (
        [], [(load.BAD_LOCATION, row)])


def test_a_row_near_another_county_is_skipped(file_rows, pharmacy_file):
    """
    At the center of another county of its state, among that county's
    areas, but over MAX_KM_FROM_COUNTY from its own county's center and
    areas.
    """
    row = next(row for row in file_rows
               if row[build.LATITUDE] and row[build.STATE_CODE] == 'NY')
    counties = {county[counties_qry.FIPS]: county
                for county in counties_load.read_counties()}
    own = counties[row[build.COUNTY]]
    own_places = [own[dbc.LOCATION]] + [
        area[dbc.LOCATION] for area in areas_load.read_areas(
            [areas_load.tract_file(row[build.STATE_CODE])])
        if area[areas_qry.COUNTY_FIPS] == row[build.COUNTY]]
    other = next(county for county in counties.values()
                 if county[counties_qry.STATE_FIPS]
                 == own[counties_qry.STATE_FIPS]
                 and not within_km(county[dbc.LOCATION], own_places,
                                   counties_qry.MAX_KM_FROM_COUNTY))
    lat, lon = to_lat_lon(other[dbc.LOCATION])
    far = {**row, build.LATITUDE: repr(lat), build.LONGITUDE: repr(lon)}
    assert load.read_sites(pharmacy_file([far])) == (
        [], [(load.BAD_LOCATION, far)])


def test_every_site_has_fields_that_fit(read_result):
    for site in read_result[0]:
        check_fields(site, qry.FIELDS, qry.TEXT_FIELDS)


def test_loading_again_keeps_peoples_own_sites(few_states_file,
                                               read_result):
    """With their ids, also the ones that are just like a loaded one."""
    load.load_sites(db=dbc.TEST_DB, file_path=few_states_file)
    ids = [dbc.create(
        qry.SITES_COLLECTION, {**read_result[0][0], OWNER: owner},
        db=dbc.TEST_DB).inserted_id for owner in ('planner', 'plan')]
    before = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    load.load_sites(db=dbc.TEST_DB, file_path=few_states_file)
    after = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    dbc.drop(qry.SITES_COLLECTION, db=dbc.TEST_DB)
    assert after == before
    assert [site[dbc.MONGO_ID] for site in after
            if site.get(OWNER)] == list(map(str, ids))


def test_loading_some_states_keeps_the_others(few_states_file, read_result):
    """
    With their ids. A load of every state, as make load_data does, deletes a
    site that isn't in the file, whichever state it's in.
    """
    elsewhere = next(
        state[states_qry.FIPS] for state in states_load.read_covered_states()
        if state[states_qry.CODE] not in areas_load.TEST_STATES)
    load.load_sites(db=dbc.TEST_DB, file_path=few_states_file)
    before = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    dbc.create(qry.SITES_COLLECTION,
               {**read_result[0][0], qry.STATE_FIPS: elsewhere},
               db=dbc.TEST_DB)
    with_it = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    load.load_sites(db=dbc.TEST_DB, file_path=few_states_file,
                    codes=areas_load.TEST_STATES)
    kept = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    load.load_sites(db=dbc.TEST_DB, file_path=few_states_file)
    after = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    dbc.drop(qry.SITES_COLLECTION, db=dbc.TEST_DB)
    assert kept == with_it
    assert after == before
