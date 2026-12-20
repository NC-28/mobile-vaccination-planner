"""
Each rule is tried on rows typed in with the sources' column names. The
loader itself reads the real files of the states of TEST_STATES, and the
expected values come from those files, the Census files and MongoDB.
"""
import collections
import csv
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

# The colleges' directory, by ID: one that gives degrees, one that doesn't,
# an office that isn't a college, and one that's closed
DIRECTORY = {
    '100001': {build.DEGREES: '1', build.SECTOR: '1', build.ACTIVE: '1'},
    '100002': {build.DEGREES: '2', build.SECTOR: '1', build.ACTIVE: '1'},
    '100004': {build.DEGREES: '1', build.SECTOR: '0', build.ACTIVE: '1'},
    '100005': {build.DEGREES: '1', build.SECTOR: '1', build.ACTIVE: '2'}}


def school(name, school_id='010000500870'):
    return {build.SCHOOL_ID: school_id, build.NCES_NAME: name}


def college(unit, name='Example College'):
    return {build.COLLEGE_ID: unit, build.NCES_NAME: name}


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
    (college('100004'), load.NO_DEGREES),
    (college('100005'), load.NO_DEGREES),
    (college('10000101'), None),
    (college('10000201'), load.BRANCH_OF_NO_DEGREES),
    (college('100003'), load.NO_DIRECTORY),
    (college('10000301'), load.NO_DIRECTORY),
    (college('10000102', 'Example College Correctional Facility'),
     load.PRISON),
], ids=['degrees', 'no degrees', 'an office', 'closed',
        'a branch of one with degrees',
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
    county_points = areas_load.points_by_county(areas)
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
    {(kind, name or None, lon, lat): (the state its source names, the county
    it names or None, why its rule leaves it out or None)} of every place in
    the files of TEST_STATES, read directly, and its count.
    """
    places = collections.Counter()
    online = {row[build.SCHOOL_ID] for row in load._rows(build.ONLINE_SCHOOLS)}
    directory = {row[build.COLLEGE_ID]: row
                 for row in load._rows(build.COLLEGE_TYPES)}

    def add(kind, state, name, lon, lat, county=None, reason=None):
        if state in areas_load.TEST_STATES:
            places[(kind, name or None, float(lon), float(lat)),
                   (state, county, reason or (None if name else load.NO_NAME))
                   ] += 1

    for row in build.school_rows():
        add(qry.SCHOOL, row[build.NCES_STATE], row[build.NCES_NAME],
            row[build.NCES_LON], row[build.NCES_LAT], row[build.NCES_COUNTY],
            load.school_reason(row, online))
    for row in build.nces_rows(build.COLLEGES, build.COLLEGE_COLUMNS):
        add(qry.COLLEGE, row[build.NCES_STATE], row[build.NCES_NAME],
            row[build.NCES_LON], row[build.NCES_LAT], row[build.NCES_COUNTY],
            load.college_reason(row, directory))
    for row in load._rows(build.LIBRARIES):
        add(qry.LIBRARY, row[build.STATE], row[build.LIBRARY_NAME],
            row[build.LONGITUDE], row[build.LATITUDE],
            row[build.TRACT][:load.TRACT_COUNTY], load.library_reason(row))
    for page in range(1, load.TOWN_HALL_PAGES + 1):
        for feature in features(load.TOWN_HALLS.format(page)):
            props = feature[build.PROPERTIES]
            add(qry.TOWN_HALL, props[load.USGS_STATE], props[load.USGS_NAME],
                *feature[build.GEOMETRY][build.COORDINATES])
    for feature in features(build.COMMUNITY_CENTRES):
        props = feature[build.PROPERTIES]
        add(qry.COMMUNITY_CENTER, props[build.FOUND_IN],
            props[build.TAGS].get(build.NAME_TAG),
            *feature[build.GEOMETRY][build.COORDINATES])
    return places


def features(path):
    with open(path, encoding=build.ENCODING) as f:
        return json.load(f)[build.FEATURES]


def place_key(kind, name, location):
    lat, lon = to_lat_lon(location)
    return kind, name or None, lon, lat


def test_each_place_is_kept_or_left_out_by_its_rule(source_places,
                                                    read_result):
    """
    Each of its own kind, with its own name and point. A place that its
    rule keeps is a site, or refused for its state, which another test
    tries.
    """
    sites, skipped = read_result
    found = collections.Counter(
        place_key(site[qry.SITE_TYPE], site[qry.NAME], site[dbc.LOCATION])
        + (None,) for site in sites)
    found.update(
        place_key(place.site_type, place.name, place.location)
        + (None if reason == load.OTHER_STATE else reason,)
        for reason, place in skipped
        if place.state in areas_load.TEST_STATES)
    expected = collections.Counter()
    for (key, (_, _, reason)), n in source_places.items():
        expected[key + (reason,)] += n
    assert found == expected


def test_only_places_outside_the_states_are_left_out_for_it(read_result):
    covered = {state[states_qry.CODE] for state in load.read_covered_states()}
    assert all((reason == load.OUTSIDE) == (place.state not in covered)
               for reason, place in read_result[1])


@pytest.fixture
def test_states_areas():
    """The areas of TEST_STATES in the test database, dropped after."""
    areas = areas_load.read_areas(
        [areas_load.tract_file(code) for code in areas_load.TEST_STATES])
    dbc.load_docs(areas_qry.AREAS_COLLECTION, areas, db=dbc.TEST_DB)
    yield areas_load.points_by_county(areas)
    dbc.drop(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)


def nearest_area(point, state_fips):
    """MongoDB's nearest area of a state to point."""
    return dbc.read_nearest(areas_qry.AREAS_COLLECTION, point, db=dbc.TEST_DB,
                            filt={counties_qry.STATE_FIPS: state_fips})


def test_each_site_has_its_source_county_or_the_nearest_areas(
        test_states_areas, source_places, read_result):
    """
    The county its source names, outside Connecticut, where the 2020 Census
    has it and an area of it is within MAX_KM_FROM_COUNTY. Else the county
    of the nearest area of its source's state, as MongoDB finds it, not the
    loader's distance code.
    """
    state_fips = {state[states_qry.CODE]: state[states_qry.FIPS]
                  for state in load.read_covered_states()}
    named = {key: (state, county) for (key, (state, county, _))
             in source_places}
    kept = nearest = 0
    for site in read_result[0]:
        state, county = named[place_key(site[qry.SITE_TYPE], site[qry.NAME],
                                        site[dbc.LOCATION])]
        if state != load.CONNECTICUT and within_km(
                site[dbc.LOCATION], test_states_areas.get(county, []),
                MAX_KM_FROM_COUNTY):
            assert site[qry.COUNTY_FIPS] == county
            kept += 1
        else:
            assert site[qry.COUNTY_FIPS] == nearest_area(
                site[dbc.LOCATION], state_fips[state])[areas_qry.COUNTY_FIPS]
            nearest += 1
    assert kept and nearest


def test_a_place_in_a_county_of_another_state_is_refused(monkeypatch):
    """
    A New York school that names Bergen County, NJ, at its center, also when
    New Jersey isn't read.
    """
    bergen = next(county for county in counties_load.read_counties()
                  if county[counties_qry.FIPS] == '34003')
    school = load.Building(qry.SCHOOL, 'Example School', '', 'NY', '34003',
                           bergen[dbc.LOCATION])
    monkeypatch.setattr(load, 'read_buildings', lambda codes: ([school], []))
    for codes in (['NY'], ['NY', 'NJ']):
        assert load.read_candidates(codes) == (
            [], [(load.OTHER_STATE, school)])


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
    """
    Each answer but the last is full, so none is missed, and raw_data holds
    only NCES's two files and these answers.
    """
    sizes = [len(features(load.TOWN_HALLS.format(page)))
             for page in range(1, load.TOWN_HALL_PAGES + 1)]
    assert set(sizes[:-1]) == {sizes[0]} and sizes[-1] < sizes[0]
    assert sorted(os.listdir(build.RAW_DATA)) == sorted(
        [os.path.basename(build.SCHOOLS), os.path.basename(build.COLLEGES)]
        + [os.path.basename(load.TOWN_HALLS.format(page))
           for page in range(1, load.TOWN_HALL_PAGES + 1)])


def test_the_built_files_keep_only_their_columns():
    """
    Those of sources.md, and of the community centers' tags those the loader
    reads: the sources also have phone numbers, emails and people's names.
    """
    for path, columns in ((build.LIBRARIES, build.LIBRARY_COLUMNS),
                          (build.COLLEGE_TYPES, build.COLLEGE_TYPE_COLUMNS),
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


def test_loading_some_states_keeps_the_others():
    """With their ids."""
    load.load_candidates(db=dbc.TEST_DB, codes=areas_load.TEST_STATES)
    before = dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    load.load_candidates(db=dbc.TEST_DB, codes=['DC'])
    after = dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    dbc.drop(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)
    assert after == before
