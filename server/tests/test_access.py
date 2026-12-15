"""
Tests for the area and access endpoints, on the real query code and MongoDB.

Each expected answer is worked out a different way from the endpoint's:
plain distances to every site where it asks MongoDB, and MongoDB where it
compares distances itself.
"""
from http.client import BAD_REQUEST, NOT_FOUND, OK

import pytest
from bson import ObjectId

import areas.load as areas_load
import areas.query as areas_qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import server.endpoints as ep
import vaccination_sites.load as vs_load
import vaccination_sites.query as vsqry
from geo.distance import distance_km

TEST_CLIENT = ep.app.test_client()

MESSAGE = 'message'  # where flask-restx puts the reason for an error
NOT_A_GEOID = '00000000000'  # no state has FIPS 00
BAD_RADII = ['0', '-1', 'nan', 'inf', 'five', '']
METER = 0.001  # in km, what distances are rounded to


@pytest.fixture(scope='module', autouse=True)
def loaded_data():
    """The real data in the test database, dropped afterwards."""
    counties_load.load_counties(db=dbc.TEST_DB)
    areas_load.load_areas(db=dbc.TEST_DB)
    vs_load.load_sites(db=dbc.TEST_DB)
    yield
    for collection in (counties_qry.COUNTIES_COLLECTION,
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


def area_path(area_id, report):
    return ep.AREA_EP.replace(f'<{ep.AREA_ID}>', area_id) + report


def get(path, radius=None):
    query = {} if radius is None else {ep.RADIUS_ARG: radius}
    return TEST_CLIENT.get(path, query_string=query)


def found(resp, model):
    """The report in a response, with the fields Swagger gives it."""
    assert resp.status_code == OK
    report = resp.get_json()
    assert set(report) == set(model)
    return report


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


@pytest.mark.parametrize('radius', BAD_RADII)
def test_a_bad_radius(an_area_per_county, radius):
    area_id = an_area_per_county[0][areas_qry.GEOID]
    resp = get(area_path(area_id, ep.ACCESS), radius)
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {MESSAGE: ep.BAD_RADIUS}
