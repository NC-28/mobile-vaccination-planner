"""
Expected values come from the built pharmacy file, the Census files and
MongoDB, so these tests check the loader against its sources rather than
against copied numbers. They read the rows of the states of TEST_STATES.
"""
import csv
from collections import Counter

import pytest

import areas.load as areas_load
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import vaccination_sites.build as build
import vaccination_sites.load as load
import vaccination_sites.query as qry
from data.checks import check_fields
from geo.points import to_lat_lon
from security.security import OWNER


@pytest.fixture(scope='module')
def file_rows():
    """The rows of the built file in the states of TEST_STATES."""
    with open(build.BUILT_FILE, newline='', encoding='utf-8') as f:
        return [row for row in csv.DictReader(f)
                if row[build.STATE_CODE] in areas_load.TEST_STATES]


def written(path, rows):
    """A pharmacy file at path with these rows."""
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, build.FILE_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return path


@pytest.fixture(scope='module')
def read_result(file_rows, tmp_path_factory):
    return load.read_sites(written(
        tmp_path_factory.mktemp('sites') / 'pharmacies.csv', file_rows))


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
    {build.LATITUDE: '0', build.LONGITUDE: '0'},
    {build.COUNTY: '36999'},
], ids=['one coordinate', 'far from its county', 'no such county'])
def test_a_row_that_cannot_be_used_is_skipped(file_rows, change, tmp_path):
    row = {**next(row for row in file_rows if row[build.LATITUDE]), **change}
    assert load.read_sites(written(tmp_path / 'pharmacies.csv', [row])) == (
        [], [(load.BAD_LOCATION, row)])


def test_every_site_has_fields_that_fit(read_result):
    for site in read_result[0]:
        check_fields(site, qry.FIELDS, qry.TEXT_FIELDS)


def test_loading_again_keeps_peoples_own_sites(read_result):
    """With their ids, also the ones that are just like a loaded one."""
    load.load_sites(db=dbc.TEST_DB)
    ids = [dbc.create(
        qry.SITES_COLLECTION, {**read_result[0][0], OWNER: owner},
        db=dbc.TEST_DB).inserted_id for owner in ('planner', 'plan')]
    before = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    load.load_sites(db=dbc.TEST_DB)
    after = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    dbc.drop(qry.SITES_COLLECTION, db=dbc.TEST_DB)
    assert after == before
    assert [site[dbc.MONGO_ID] for site in after
            if site.get(OWNER)] == list(map(str, ids))
