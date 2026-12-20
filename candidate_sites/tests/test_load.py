"""
Each rule is tried on rows typed in with the sources' column names. The
loader itself reads the real files of the states of TEST_STATES, and the
expected values come from those files, the Census files and MongoDB.
"""
import collections
import csv
import glob
import json
import os

import pytest

import areas.load as areas_load
import areas.query as areas_qry
import candidate_sites.build as build
import candidate_sites.load as load
import candidate_sites.query as qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import states.query as states_qry
import vaccination_sites.query as sites_qry
from data.checks import check_fields
from counties.query import MAX_KM_FROM_COUNTY
from geo.distance import latitude, within_km
from geo.points import make_point, to_lat_lon
from security.security import OWNER

# The colleges' directory, by ID: one that gives degrees, one that doesn't
DIRECTORY = {
    '100001': {build.DEGREES: '1', build.SECTOR: '1', build.ACTIVE: '1'},
    '100002': {build.DEGREES: '2', build.SECTOR: '1', build.ACTIVE: '1'}}
CONNECTICUT_FIPS = '09'
# Radii to search for a site's nearest area, smallest first: the first one
# that finds any area finds the nearest.
SEARCH_KM = (1, 10, 100)


def school(name, school_id='010000500870'):
    return {build.SCHOOL_ID: school_id, build.SCHOOL_NAME: name}


def college(unit, name='Example College'):
    return {build.COLLEGE_ID: unit, load.NAME: name}


def library(kind, status='00'):
    return {build.OUTLET_TYPE: kind, build.STATUS: status}


@pytest.mark.parametrize('row, online, reason', [
    (school('Lincoln Elementary'), {'010000500870'}, load.ONLINE),
    (school('Harris County Juvenile Detention Center'), set(),
     load.DETENTION),
    (school('Bexar County JJAEP'), set(), load.DETENTION),
    (school('Lincoln Elementary'), set(), None),
], ids=['online', 'detention center', 'JJAEP', 'a school'])
def test_the_schools_left_out(row, online, reason):
    assert load.school_reason(row, online) == reason


@pytest.mark.parametrize('row, reason', [
    (college('100001'), None),
    (college('100002'), load.NO_DEGREES),
    (college('10000101'), None),
    (college('10000201'), load.BRANCH_OF_NO_DEGREES),
    (college('100003'), load.NO_DIRECTORY),
    (college('10000301'), load.NO_DIRECTORY),
    (college('10000102', 'Example College Correctional Facility'),
     load.PRISON),
], ids=['degrees', 'no degrees', 'a branch of one with degrees',
        'a branch of one without', 'in no directory',
        'a branch of one in no directory', 'a prison program'])
def test_the_colleges_left_out(row, reason):
    assert load.college_reason(row, DIRECTORY) == reason


@pytest.mark.parametrize('kind, status, reason', [
    ('CE', '00', None),
    ('BR', '00', None),
    ('BS', '00', load.NOT_A_LIBRARY),
    ('BR', load.CLOSED_FOR_NOW, load.CLOSED),
], ids=['main', 'branch', 'bookmobile', 'closed for now'])
def test_the_libraries_left_out(kind, status, reason):
    assert load.library_reason(library(kind, status)) == reason


def test_a_community_centre_without_a_name(monkeypatch):
    centre = load.Building(None, None, '', 'NY', None, make_point(42, -76))
    for reader in ('_schools', '_colleges', '_libraries', '_town_halls'):
        monkeypatch.setattr(load, reader, lambda: iter(()))
    monkeypatch.setattr(load, '_community_centres',
                        lambda: iter([(centre, None)]))
    assert load.read_buildings({'NY'}) == ([], [(
        load.NO_NAME, centre._replace(site_type=qry.COMMUNITY_CENTER))])


def test_the_county_in_connecticut():
    """The nearest area's, even where the source names a 2020 county."""
    areas = sorted(areas_load.read_areas([areas_load.tract_file('CT')]),
                   key=lambda area: latitude(area[dbc.LOCATION]))
    points = [area[dbc.LOCATION] for area in areas]
    county_points = collections.defaultdict(list)
    for area in areas:
        county_points[area[areas_qry.COUNTY_FIPS]].append(area[dbc.LOCATION])
    counties = {county[counties_qry.FIPS]: county
                for county in counties_load.read_counties()}
    area = next(area for area in areas
                if area[areas_qry.COUNTY_FIPS] != '09001'
                and within_km(area[dbc.LOCATION], county_points['09001'],
                              MAX_KM_FROM_COUNTY))
    building = load.Building(None, 'Town Hall', '', load.CONNECTICUT, '09001',
                             area[dbc.LOCATION])
    assert load.county_of(building, counties, areas, points,
                          county_points) == area[areas_qry.COUNTY_FIPS]


@pytest.fixture(scope='module')
def read_result():
    return load.read_candidates(areas_load.TEST_STATES)


@pytest.fixture(scope='module')
def source_places():
    """
    (kind, state, name or None, lon, lat, the county the source names or
    None) of every place in the files of TEST_STATES, read directly.
    """
    places = []

    def add(kind, state, name, lon, lat, county=None):
        if state in areas_load.TEST_STATES:
            places.append((kind, state, name or None, float(lon), float(lat),
                           county))

    for row in build.school_rows():
        add(qry.SCHOOL, row['STATE'], row[build.SCHOOL_NAME], row['LON'],
            row['LAT'], row['CNTY'])
    with open(load.COLLEGES, newline='', encoding=build.NCES_ENCODING) as f:
        for values in csv.reader(f, delimiter=build.NCES_DELIMITER):
            row = dict(zip(load.COLLEGE_COLUMNS, values))
            add(qry.COLLEGE, row['STATE'], row['NAME'], row['LON'],
                row['LAT'], row['CNTY'])
    with open(build.LIBRARIES, newline='', encoding=build.ENCODING) as f:
        for row in csv.DictReader(f):
            add(qry.LIBRARY, row[build.STATE], row[build.LIBRARY_NAME],
                row[build.LONGITUDE], row[build.LATITUDE],
                row[build.TRACT][:5])
    for path in glob.glob(load.TOWN_HALLS.format('*')):
        with open(path, encoding=build.ENCODING) as f:
            for feature in json.load(f)[build.FEATURES]:
                props = feature[build.PROPERTIES]
                add(qry.TOWN_HALL, props[load.USGS_STATE],
                    props[load.USGS_NAME],
                    *feature[build.GEOMETRY][build.COORDINATES])
    with open(build.COMMUNITY_CENTRES, encoding=build.ENCODING) as f:
        for feature in json.load(f)[build.FEATURES]:
            props = feature[build.PROPERTIES]
            add(qry.COMMUNITY_CENTER, props[build.FOUND_IN],
                props[build.TAGS].get(build.NAME_TAG),
                *feature[build.GEOMETRY][build.COORDINATES])
    return places


def place_key(kind, name, location):
    lat, lon = to_lat_lon(location)
    return kind, name or None, lon, lat


def test_every_place_of_the_states_is_a_site_or_skipped(
        source_places, read_result):
    """Each of its own kind, with its own name and point."""
    sites, skipped = read_result
    found = collections.Counter(
        place_key(site[qry.SITE_TYPE], site[qry.NAME], site[dbc.LOCATION])
        for site in sites)
    found.update(place_key(place.site_type, place.name, place.location)
                 for _, place in skipped
                 if place.state in areas_load.TEST_STATES)
    assert found == collections.Counter(
        place[:1] + place[2:5] for place in source_places)


def test_only_places_outside_the_states_are_left_out_for_it(read_result):
    covered = {state[states_qry.CODE] for state in load.read_covered_states()}
    assert all((reason == load.OUTSIDE) == (place.state not in covered)
               for reason, place in read_result[1])


@pytest.fixture(scope='module')
def county_areas():
    """County FIPS -> the points of its areas, of TEST_STATES."""
    points = collections.defaultdict(list)
    for area in areas_load.read_areas(
            [areas_load.tract_file(code) for code in areas_load.TEST_STATES]):
        points[area[areas_qry.COUNTY_FIPS]].append(area[dbc.LOCATION])
    return points


def test_a_source_county_near_the_place_is_kept(source_places, read_result,
                                                county_areas):
    """Outside Connecticut, where the 2020 Census has it."""
    named = {place[:1] + place[2:5]: place[5] for place in source_places}
    kept = 0
    for site in read_result[0]:
        county = named[place_key(site[qry.SITE_TYPE], site[qry.NAME],
                                 site[dbc.LOCATION])]
        if (site[qry.STATE_FIPS] != CONNECTICUT_FIPS
                and within_km(site[dbc.LOCATION], county_areas[county],
                              MAX_KM_FROM_COUNTY)):
            assert site[qry.COUNTY_FIPS] == county
            kept += 1
    assert kept


def nearest_area(point):
    for km in SEARCH_KM:
        near = dbc.read_within(areas_qry.AREAS_COLLECTION, point, km,
                               db=dbc.TEST_DB)
        if near:
            return near[0]


@pytest.fixture
def test_states_areas():
    """The areas of TEST_STATES in the test database, dropped after."""
    dbc.load_docs(areas_qry.AREAS_COLLECTION, areas_load.read_areas(
        [areas_load.tract_file(code) for code in areas_load.TEST_STATES]),
        db=dbc.TEST_DB)
    yield
    dbc.drop(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)


def test_the_other_sites_get_the_nearest_areas_county(test_states_areas,
                                                      read_result):
    """
    MongoDB, not the loader's distance code, finds the nearest area of
    every town hall and community centre, which name no county.
    """
    others = [site for site in read_result[0] if site[qry.SITE_TYPE] in (
        qry.TOWN_HALL, qry.COMMUNITY_CENTER)]
    assert others
    for site in others:
        assert site[qry.COUNTY_FIPS] == nearest_area(site[dbc.LOCATION])[
            areas_qry.COUNTY_FIPS]


def test_each_site_is_in_its_countys_state(read_result):
    state_fips = {county[counties_qry.FIPS]: county[counties_qry.STATE_FIPS]
                  for county in counties_load.read_counties()}
    assert all(site[qry.STATE_FIPS] == state_fips[site[qry.COUNTY_FIPS]]
               for site in read_result[0])


def test_every_site_gets_the_default_capacity(read_result):
    assert {site[qry.CAPACITY] for site in read_result[0]} == {
        qry.DEFAULT_CAPACITY}


def test_every_site_has_fields_that_fit(read_result):
    for site in read_result[0]:
        check_fields(site, qry.FIELDS, sites_qry.TEXT_FIELDS)


def test_the_town_halls_are_every_answer_of_the_service():
    """Numbered from 1 without a gap, so none is missed."""
    pages = sorted(int(path.rsplit('_', 1)[1].split('.')[0])
                   for path in glob.glob(load.TOWN_HALLS.format('*')))
    assert pages == list(range(1, len(pages) + 1))
    assert sorted(os.listdir(build.RAW_DATA)) == sorted(
        [os.path.basename(build.SCHOOLS), os.path.basename(load.COLLEGES)]
        + [os.path.basename(load.TOWN_HALLS.format(page)) for page in pages])


def test_the_built_files_keep_only_what_the_loader_reads():
    """The sources also have phone numbers, emails and people's names."""
    for path, columns in ((build.LIBRARIES, build.LIBRARY_COLUMNS),
                          (build.COLLEGE_TYPES, build.COLLEGE_COLUMNS),
                          (build.ONLINE_SCHOOLS, (build.SCHOOL_ID,))):
        with open(path, newline='', encoding=build.ENCODING) as f:
            assert tuple(next(csv.reader(f))) == columns
    with open(build.COMMUNITY_CENTRES, encoding=build.ENCODING) as f:
        features = json.load(f)[build.FEATURES]
    assert {tag for feature in features
            for tag in feature[build.PROPERTIES][build.TAGS]} == set(
                build.KEPT_TAGS)


def test_loading_again_keeps_peoples_own_sites(read_result):
    """With their ids, also the ones that are just like a loaded one."""
    load.load_candidates(db=dbc.TEST_DB, codes=areas_load.TEST_STATES)
    ids = [dbc.create(
        qry.CANDIDATES_COLLECTION, {**read_result[0][0], OWNER: owner},
        db=dbc.TEST_DB).inserted_id for owner in ('planner', 'plan')]
    before = dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    load.load_candidates(db=dbc.TEST_DB, codes=areas_load.TEST_STATES)
    after = dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    dbc.drop(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)
    assert after == before
    assert [site[dbc.MONGO_ID] for site in after
            if site.get(OWNER)] == list(map(str, ids))
