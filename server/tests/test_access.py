"""
Tests for the county, area and access endpoints, on the real query code and
MongoDB.

Each expected answer is worked out a different way from the endpoint's:
plain distances to every site where it asks MongoDB, and MongoDB where it
compares distances itself.
"""
import math
from collections import defaultdict
from http.client import BAD_REQUEST, NOT_FOUND, OK
from operator import itemgetter

import pytest
from bson import ObjectId

import areas.load as areas_load
import areas.query as areas_qry
import candidate_sites.load as cs_load
import candidate_sites.query as csqry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import server.area_endpoints as ep
import states.load as states_load
import states.query as states_qry
import vaccination_sites.load as vs_load
import vaccination_sites.query as vsqry
from geo.distance import MAX_DISTANCE_KM, distance_km
from server.endpoints import app

TEST_CLIENT = app.test_client()

MESSAGE = 'message'  # where flask-restx puts the reason for an error
NOT_A_GEOID = '00000000000'  # no state has FIPS 00
NOT_A_COUNTY = '00000'
NOT_A_STATE = 'ZZ'
NOT_AN_ID = 'not-an-id'
DEMO_COUNTY = '36007'
MAX_AREAS = 100  # bigger counties are slow to compare
BAD_RADII = ['0', '-1', 'nan', 'inf', 'five', '',
             str(math.nextafter(MAX_DISTANCE_KM, math.inf)), '1e307']
METER = 0.001  # in km, what distances are rounded to


@pytest.fixture(scope='module', autouse=True)
def loaded_data():
    """The real data in the test database, dropped afterwards."""
    states_load.load_states(db=dbc.TEST_DB)
    counties_load.load_counties(db=dbc.TEST_DB)
    vs_load.load_sites(db=dbc.TEST_DB, codes=areas_load.TEST_STATES)
    # areas go in backwards, so no test can pass just by the stored order
    dbc.drop(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)
    dbc.create_many(areas_qry.AREAS_COLLECTION, areas_load.read_areas()[::-1],
                    db=dbc.TEST_DB)
    dbc.create_geo_index(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)
    yield
    for collection in (states_qry.STATES_COLLECTION,
                       counties_qry.COUNTIES_COLLECTION,
                       areas_qry.AREAS_COLLECTION, vsqry.SITES_COLLECTION):
        dbc.drop(collection, db=dbc.TEST_DB)


@pytest.fixture(autouse=True)
def only_the_test_db(endpoints_use_test_db):
    """No test here can touch the real database."""


@pytest.fixture(scope='module')
def an_area_per_county():
    """The first area the raw files give for each county."""
    areas = {}
    for area in areas_load.read_areas():
        areas.setdefault(area[areas_qry.COUNTY_FIPS], area)
    return list(areas.values())


@pytest.fixture(scope='module')
def small_counties():
    """The raw areas of every county with up to MAX_AREAS, by county."""
    counties = defaultdict(list)
    for area in areas_load.read_areas():
        counties[area[areas_qry.COUNTY_FIPS]].append(area)
    return {county: areas for county, areas in counties.items()
            if len(areas) <= MAX_AREAS}


@pytest.fixture(scope='module')
def demo_candidates(read_raw):
    """The demo county's raw candidate sites, stored, with their ids."""
    sites = [dict(site) for site in read_raw(cs_load.read_candidates)
             if site[csqry.COUNTY_FIPS] == DEMO_COUNTY]
    dbc.drop(csqry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)
    dbc.create_many(csqry.CANDIDATES_COLLECTION, sites, db=dbc.TEST_DB)
    yield [{**site, csqry.ID: str(site[dbc.MONGO_ID])} for site in sites]
    dbc.drop(csqry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture
def deactivate():
    """A function that closes stored sites until the test ends."""
    closed = []

    def close(site_ids):
        ids = [ObjectId(site_id) for site_id in site_ids]
        closed.extend(ids)
        set_active(ids, False)
    yield close
    set_active(closed, True)


def set_active(ids, active):
    dbc.get_collection(vsqry.SITES_COLLECTION, db=dbc.TEST_DB).update_many(
        {dbc.MONGO_ID: {'$in': ids}}, {'$set': {vsqry.ACTIVE: active}})


def site_distances(point):
    """How far every active site is from point, by id."""
    return {site[dbc.MONGO_ID]: distance_km(point, site[dbc.LOCATION])
            for site in dbc.read(vsqry.SITES_COLLECTION, db=dbc.TEST_DB,
                                 no_id=False) if site[vsqry.ACTIVE]}


def sites_around(area, radius_km):
    """The ids of the active sites MongoDB finds in range of an area."""
    return [site[dbc.MONGO_ID] for site in dbc.read_within(
        vsqry.SITES_COLLECTION, area[dbc.LOCATION], radius_km,
        db=dbc.TEST_DB, no_id=False) if site[vsqry.ACTIVE]]


def area_path(area_id, report):
    return ep.AREA_EP.replace(f'<{ep.AREA_ID}>', area_id) + report


def counties_path(code):
    return ep.COUNTIES_EP.replace(f'<{ep.STATE_CODE}>', code)


def coverage_path(site_id):
    return f'{ep.CANDIDATES_EP}/{site_id}{ep.COVERAGE}'


def get(path, radius=None, county=None):
    query = {ep.RADIUS_ARG: radius, ep.COUNTY_ARG: county}
    return TEST_CLIENT.get(path, query_string={
        arg: value for arg, value in query.items() if value is not None})


def found(resp, model):
    """The report in a response, with the fields Swagger gives it."""
    assert resp.status_code == OK
    report = resp.get_json()
    assert set(report) == set(model)
    return report


def test_counties_of_every_state():
    """Between them, the states give every county in the Census file."""
    by_fips = itemgetter(counties_qry.FIPS)
    expected = defaultdict(list)
    for county in counties_load.read_counties():
        del county[dbc.MONGO_ID]
        expected[county[counties_qry.STATE_FIPS]].append(county)
    for state in states_load.read_states():
        resp = get(counties_path(state[states_qry.CODE]))
        counties = found(resp, ep.counties_model)[ep.COUNTIES_RESP]
        assert (sorted(counties, key=by_fips)
                == sorted(expected.pop(state[states_qry.FIPS]), key=by_fips))
        assert all(set(county) == set(ep.county_model) for county in counties)
    assert not expected


@pytest.mark.parametrize('code', [NOT_A_STATE, '36'])
def test_counties_of_an_unknown_state(code):
    """A code no state has, and a FIPS code in place of the letters."""
    resp = get(counties_path(code))
    assert resp.status_code == NOT_FOUND
    assert resp.get_json() == {MESSAGE: ep.NO_STATE}


@pytest.mark.parametrize('radius', [1, None, 10])
def test_area_access(an_area_per_county, radius):
    radius_km = radius or ep.DEFAULT_RADIUS_KM
    outcomes = set()
    for area in an_area_per_county:
        report = found(get(area_path(area[areas_qry.GEOID], ep.ACCESS),
                           radius), ep.area_access_model)
        distances = site_distances(area[dbc.LOCATION])
        in_range = {site_id for site_id, km in distances.items()
                    if km <= radius_km}
        providers = report['providers_in_range']
        assert report['area_id'] == area[areas_qry.GEOID]
        assert report['radius_km'] == radius_km
        assert report['has_access'] is bool(in_range)
        assert len(providers) == len(in_range)
        assert set(providers) == in_range
        nearest_first = [distances[site_id] for site_id in providers]
        assert nearest_first == pytest.approx(sorted(nearest_first))
        outcomes.add(report['has_access'])
    assert outcomes == {True, False}


def test_closed_sites_give_no_access(an_area_per_county, deactivate):
    paths = [area_path(area[areas_qry.GEOID], ep.ACCESS)
             for area in an_area_per_county]
    path, before = next((path, report) for path in paths
                        if (report := get(path).get_json())['has_access'])
    deactivate(before['providers_in_range'])
    assert get(path).get_json() == {**before, 'has_access': False,
                                    'providers_in_range': []}


def test_nearest_provider(an_area_per_county):
    for area in an_area_per_county:
        path = area_path(area[areas_qry.GEOID], ep.NEAREST_PROVIDER)
        nearest = found(get(path), ep.nearest_provider_model)
        distances = site_distances(area[dbc.LOCATION])
        closest = min(distances.values())
        # distances, not ids, are compared: sites can share a location
        assert distances[nearest['provider_id']] == pytest.approx(closest)
        assert nearest['distance_km'] == pytest.approx(closest, abs=METER)


def test_a_closed_site_is_never_the_nearest(an_area_per_county, deactivate):
    area = an_area_per_county[0]
    path = area_path(area[areas_qry.GEOID], ep.NEAREST_PROVIDER)
    closed = get(path).get_json()['provider_id']
    deactivate([closed])
    nearest = get(path).get_json()
    closest = min(site_distances(area[dbc.LOCATION]).values())
    assert nearest['provider_id'] != closed
    assert nearest['distance_km'] == pytest.approx(closest, abs=METER)


def test_no_nearest_provider_if_every_site_is_closed(an_area_per_county,
                                                     deactivate):
    area = an_area_per_county[0]
    deactivate(site_distances(area[dbc.LOCATION]))
    resp = get(area_path(area[areas_qry.GEOID], ep.NEAREST_PROVIDER))
    assert resp.status_code == NOT_FOUND
    assert resp.get_json() == {MESSAGE: ep.NO_PROVIDER}


@pytest.mark.parametrize('report', [ep.ACCESS, ep.NEAREST_PROVIDER])
def test_an_unknown_area(report):
    resp = get(area_path(NOT_A_GEOID, report))
    assert resp.status_code == NOT_FOUND
    assert resp.get_json() == {MESSAGE: ep.NO_AREA}


def underserved(county, radius=None):
    """A county's underserved areas, checked to be in the right order."""
    resp = get(ep.UNDERSERVED_EP, radius, county)
    areas = found(resp, ep.underserved_model)[ep.AREAS_RESP]
    order = [(-area[areas_qry.POPULATION], area[areas_qry.ID])
             for area in areas]
    assert order == sorted(order)
    return areas


@pytest.mark.parametrize('radius', [1, None, 10])
def test_areas_with_their_access(small_counties, radius):
    """
    Every area is listed once. MongoDB finds a site around those that have
    access, and /access/underserved lists the others.
    """
    radius_km = radius or ep.DEFAULT_RADIUS_KM
    outcomes = set()
    for county, areas in small_counties.items():
        listed = found(get(ep.AREAS_EP, radius, county),
                       ep.areas_model)[ep.AREAS_RESP]
        assert sorted(listed, key=itemgetter(areas_qry.ID)) == [
            {areas_qry.ID: area[areas_qry.GEOID],
             areas_qry.POPULATION: area[areas_qry.TARGET_POPULATION],
             dbc.LOCATION: area[dbc.LOCATION],
             ep.HAS_ACCESS: bool(sites_around(area, radius_km))}
            for area in sorted(areas, key=itemgetter(areas_qry.GEOID))]
        without = {area[areas_qry.ID] for area in listed
                   if not area[ep.HAS_ACCESS]}
        assert without == {area[areas_qry.ID]
                           for area in underserved(county, radius)}
        assert all(set(area) == set(ep.area_with_access_model)
                   for area in listed)
        outcomes.update(area[ep.HAS_ACCESS] for area in listed)
    assert outcomes == {True, False}


def expected_underserved(areas, radius_km):
    """The raw areas MongoDB finds no active site around, in id order."""
    return [{areas_qry.ID: area[areas_qry.GEOID],
             areas_qry.POPULATION: area[areas_qry.TARGET_POPULATION],
             dbc.LOCATION: area[dbc.LOCATION]}
            for area in sorted(areas, key=itemgetter(areas_qry.GEOID))
            if not sites_around(area, radius_km)]


@pytest.mark.parametrize('radius', [1, None, 10])
def test_underserved_areas(small_counties, radius):
    count = 0
    for county, areas in small_counties.items():
        listed = underserved(county, radius)
        assert (sorted(listed, key=itemgetter(areas_qry.ID))
                == expected_underserved(areas,
                                        radius or ep.DEFAULT_RADIUS_KM))
        assert all(set(area) == set(ep.access_area_model) for area in listed)
        count += len(listed)
    assert 0 < count < sum(map(len, small_counties.values()))


def test_an_area_is_underserved_once_its_sites_close(small_counties,
                                                     deactivate):
    county, areas = next(iter(small_counties.items()))
    before = {area[areas_qry.ID] for area in underserved(county)}
    served = next(area for area in areas
                  if area[areas_qry.GEOID] not in before)
    deactivate(sites_around(served, ep.DEFAULT_RADIUS_KM))
    after = underserved(county)
    assert served[areas_qry.GEOID] in {area[areas_qry.ID] for area in after}
    assert (sorted(after, key=itemgetter(areas_qry.ID))
            == expected_underserved(areas, ep.DEFAULT_RADIUS_KM))


@pytest.mark.parametrize('path', [ep.AREAS_EP, ep.UNDERSERVED_EP])
@pytest.mark.parametrize('county', [None, ''])
def test_a_county_is_required(path, county):
    resp = get(path, county=county)
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {MESSAGE: ep.NO_COUNTY}


@pytest.mark.parametrize('path', [ep.AREAS_EP, ep.UNDERSERVED_EP])
def test_a_county_with_no_areas_loaded(path):
    """A real county in another state, and a code no county has."""
    with_areas = {area[areas_qry.COUNTY_FIPS]
                  for area in areas_load.read_areas()}
    elsewhere = next(county[counties_qry.FIPS]
                     for county in counties_load.read_counties()
                     if county[counties_qry.FIPS] not in with_areas)
    for county in (elsewhere, NOT_A_COUNTY):
        resp = get(path, county=county)
        assert resp.status_code == NOT_FOUND
        assert resp.get_json() == {MESSAGE: ep.NO_AREAS}


@pytest.mark.parametrize('radius', [1, None, 10])
def test_candidate_coverage(small_counties, demo_candidates, radius):
    """
    Only underserved areas in the site's own county count, as in the
    optimizer. At 10 km some sites have another county's in range too.
    """
    radius_km = radius or ep.DEFAULT_RADIUS_KM
    people = {area[areas_qry.ID]: area[areas_qry.POPULATION]
              for area in expected_underserved(small_counties[DEMO_COUNTY],
                                               radius_km)}
    outcomes = set()
    for site in demo_candidates:
        report = found(get(coverage_path(site[csqry.ID]), radius),
                       ep.candidate_coverage_model)
        in_range = {area[areas_qry.GEOID] for area in dbc.read_within(
            areas_qry.AREAS_COLLECTION, site[dbc.LOCATION], radius_km,
            db=dbc.TEST_DB)}
        reached = sorted(in_range & set(people))
        assert report['candidate_id'] == site[csqry.ID]
        assert sorted(report['area_ids']) == reached
        assert report['reachable_population'] == sum(
            people[area_id] for area_id in reached)
        outcomes.add(bool(reached))
    assert outcomes == {True, False}


@pytest.mark.parametrize('site_id', [NOT_AN_ID, str(ObjectId())])
def test_coverage_of_an_unknown_candidate(site_id):
    """A malformed id, and a well-formed one no site has."""
    resp = get(coverage_path(site_id))
    assert resp.status_code == NOT_FOUND
    assert resp.get_json() == {MESSAGE: ep.NO_SITE}


@pytest.mark.parametrize('radius', BAD_RADII)
def test_a_bad_radius(an_area_per_county, demo_candidates, radius):
    area = an_area_per_county[0]
    for resp in (get(area_path(area[areas_qry.GEOID], ep.ACCESS), radius),
                 get(ep.AREAS_EP, radius, area[areas_qry.COUNTY_FIPS]),
                 get(ep.UNDERSERVED_EP, radius, area[areas_qry.COUNTY_FIPS]),
                 get(coverage_path(demo_candidates[0][csqry.ID]), radius)):
        assert resp.status_code == BAD_REQUEST
        assert resp.get_json() == {MESSAGE: ep.BAD_RADIUS}
