"""
Tests for the site endpoints, on the real query code and MongoDB.

Expected sites come from the raw source files or are read directly from
MongoDB, never through the query functions the endpoints use.
"""
import json
import math
from collections import namedtuple
from http.client import (
    BAD_REQUEST,
    CREATED,
    NO_CONTENT,
    NOT_FOUND,
    OK,
    REQUEST_ENTITY_TOO_LARGE,
)

import pytest
from bson import ObjectId

import areas.load as areas_load
import areas.query as areas_qry
import candidate_sites.load as cs_load
import candidate_sites.query as csqry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import server.shared as shared
import server.site_endpoints as ep
import vaccination_sites.load as vs_load
import vaccination_sites.query as vsqry
from geo.distance import distance_km, within_km
from security.security import OWNER
from server.endpoints import app

TEST_CLIENT = app.test_client()
ME = 'planner'
CLARK = '32003'  # Clark County, Nevada, one of the widest

OPEN_HOURS = {'days': ['Mon', 'Wed', 'Sat'], 'start': '09:00', 'end': '17:00'}

# path: the endpoint; read_sites: reads the raw files; model: in Swagger;
# optional: the fields a site can have that no raw file does
SiteType = namedtuple('SiteType',
                      'path qry collection read_sites model optional')
SITE_TYPES = [
    SiteType(ep.SITES_EP, vsqry, vsqry.SITES_COLLECTION, vs_load.read_sites,
             ep.new_vaccination_site_model, {}),
    SiteType(ep.CANDIDATES_EP, csqry, csqry.CANDIDATES_COLLECTION,
             cs_load.read_candidates, ep.new_candidate_site_model,
             {csqry.AVAILABILITY: OPEN_HOURS}),
]

MESSAGE = 'message'  # where flask-restx puts the reason for an error
SWAGGER_EP = '/swagger.json'
NOT_AN_ID = 'not-an-id'
NOT_JSON_OBJECTS = [
    ('null', shared.NOT_AN_OBJECT),
    ('[]', shared.NOT_AN_OBJECT),
    ('"text"', shared.NOT_AN_OBJECT),
    ('{', shared.NOT_JSON),
    pytest.param('[' * 100_000, shared.NOT_JSON, id='too deep to read'),
    pytest.param('{"name": ' + '[' * 50_000 + ']' * 50_000 + '}',
                 shared.NOT_JSON, id='too deep to show')]
BIGGEST_INT = 2 ** 63 - 1  # in MongoDB


def nested(levels):
    value = {}
    for _ in range(levels):
        value = {'a': value}
    return value


# Values that can't be stored
NOT_STORABLE = {'too big a number': BIGGEST_INT + 1,
                'null byte in a name': {'a\0b': 1}}
# Values that would break every later read
NOT_READABLE = {'NaN': math.nan, 'infinity': math.inf,
                'NaN inside a list': [{'a': math.nan}],
                'nested too deep': nested(shared.MAX_LEVELS),
                # MongoDB's driver reads this back as an object, not as JSON
                'database reference': {'$ref': 'a', '$id': 'b'},
                'reference inside a list': [{'a': {'$ref': 'a', '$id': 'b'}}]}


@pytest.fixture(scope='module', params=SITE_TYPES, ids=lambda t: t.path)
def site_type(request):
    return request.param


@pytest.fixture(scope='module')
def raw_sites(site_type, read_raw):
    """
    The sites in the raw files of the states that are on, among TEST_STATES,
    all of them in the test database. Listing every county of the country
    would take too long.
    """
    on = {area[counties_qry.STATE_FIPS] for area in areas_load.read_areas()}
    sites = [site for site in read_raw(site_type.read_sites)
             if site[site_type.qry.STATE_FIPS] in on]
    counties_load.load_counties(db=dbc.TEST_DB)
    areas_load.load_areas(db=dbc.TEST_DB)
    dbc.drop(site_type.collection, db=dbc.TEST_DB)
    dbc.create_many(site_type.collection, [dict(site) for site in sites],
                    db=dbc.TEST_DB)
    yield sites
    dbc.drop(site_type.collection, db=dbc.TEST_DB)
    dbc.drop(counties_qry.COUNTIES_COLLECTION, db=dbc.TEST_DB)
    dbc.drop(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture(autouse=True)
def only_raw_sites_stay(site_type, raw_sites, logged_in):
    """Remove whatever a test added."""
    ids = [ObjectId(site_id) for site_id in in_database(site_type)]
    yield
    dbc.get_collection(site_type.collection, db=dbc.TEST_DB).delete_many(
        {dbc.MONGO_ID: {'$nin': ids}})


@pytest.fixture
def new_site(raw_sites):
    return raw_sites[0]


@pytest.fixture
def stored_site(site_type, new_site):
    """My own copy of a real site, stored without using the API."""
    site = {**new_site, OWNER: ME}
    site_id = dbc.create(site_type.collection, dict(site),
                         db=dbc.TEST_DB).inserted_id
    return {**site, site_type.qry.ID: str(site_id)}


def in_database(site_type):
    """Every stored site as the API should show it, keyed by id."""
    sites = {}
    for site in dbc.read(site_type.collection, db=dbc.TEST_DB, no_id=False):
        site_id = site.pop(dbc.MONGO_ID)
        sites[site_id] = {**site, site_type.qry.ID: site_id}
    return sites


def listed(site_type, county):
    """The sites the list endpoint gives, checked to have their own ids."""
    resp = TEST_CLIENT.get(site_type.path,
                           query_string={ep.COUNTY_ARG: county})
    assert resp.status_code == OK
    sites = resp.get_json()[ep.SITES_RESP]
    stored = in_database(site_type)
    assert all(site == stored[site[site_type.qry.ID]] for site in sites)
    return sites


def comparable(sites, qry):
    """Sites in a fixed order and without ids, which raw files don't have."""
    return sorted(json.dumps({k: v for k, v in site.items() if k != qry.ID},
                             sort_keys=True) for site in sites)


def site_path(site_type, site):
    return f'{site_type.path}/{site[site_type.qry.ID]}'


def reason(function, *args):
    """Why a query function rejects these arguments."""
    with pytest.raises(ValueError) as error:
        function(*args, db=dbc.TEST_DB)
    return str(error.value)


def test_list_by_county(site_type, raw_sites):
    """Every county with sites, and one without."""
    qry = site_type.qry
    with_sites = {site[qry.COUNTY_FIPS] for site in raw_sites}
    without = min({county[dbc.MONGO_ID]
                   for county in counties_load.read_counties()} - with_sites)
    for county in [*with_sites, without]:
        expected = [site for site in raw_sites
                    if site[qry.COUNTY_FIPS] == county]
        assert (comparable(listed(site_type, county), qry)
                == comparable(expected, qry))


@pytest.mark.parametrize('query', [{}, {ep.COUNTY_ARG: ''}], ids=str)
def test_a_list_needs_a_county(site_type, query):
    resp = TEST_CLIENT.get(site_type.path, query_string=query)
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {MESSAGE: ep.NO_COUNTY}


def test_get_a_site(site_type, stored_site):
    resp = TEST_CLIENT.get(site_path(site_type, stored_site))
    assert resp.status_code == OK
    assert resp.get_json() == stored_site


def test_add_a_site(site_type, new_site):
    """With every field a site can have."""
    before = in_database(site_type)
    site = {**new_site, **site_type.optional}
    resp = TEST_CLIENT.post(site_type.path, json=site)
    assert resp.status_code == CREATED
    added = resp.get_json()
    site_id = added[site_type.qry.ID]
    assert added == {**site, OWNER: ME, site_type.qry.ID: site_id}
    assert site_id not in before
    assert in_database(site_type) == {**before, site_id: added}


def test_update_changes_only_the_fields_sent(site_type, stored_site):
    qry = site_type.qry
    before = in_database(site_type)
    changes = {qry.CAPACITY: stored_site[qry.CAPACITY] + 1}
    resp = TEST_CLIENT.put(site_path(site_type, stored_site), json=changes)
    assert resp.status_code == OK
    updated = {**stored_site, **changes}
    assert resp.get_json() == updated
    assert in_database(site_type) == {**before, stored_site[qry.ID]: updated}


def test_delete_a_site(site_type, stored_site):
    expected = in_database(site_type)
    del expected[stored_site[site_type.qry.ID]]
    resp = TEST_CLIENT.delete(site_path(site_type, stored_site))
    assert resp.status_code == NO_CONTENT
    assert not resp.data
    assert in_database(site_type) == expected


@pytest.mark.parametrize('site_id', [NOT_AN_ID, str(ObjectId())])
def test_an_id_with_no_site(site_type, new_site, site_id):
    """A malformed id, and a well-formed one no site has."""
    before = in_database(site_type)
    path = site_path(site_type, {site_type.qry.ID: site_id})
    for resp in (TEST_CLIENT.get(path), TEST_CLIENT.put(path, json=new_site),
                 TEST_CLIENT.delete(path)):
        assert resp.status_code == NOT_FOUND
        assert resp.get_json() == {MESSAGE: ep.NO_SITE}
    assert in_database(site_type) == before


def test_an_invalid_site_is_not_added(site_type, new_site):
    qry = site_type.qry
    before = in_database(site_type)
    bad_site = {**new_site, qry.CAPACITY: -1}
    resp = TEST_CLIENT.post(site_type.path, json=bad_site)
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {MESSAGE: reason(qry.add_site, bad_site)}
    assert in_database(site_type) == before


@pytest.fixture
def nevada_areas():
    """Nevada's areas too, though it's off, deleted afterwards."""
    areas = areas_load.read_areas([areas_load.tract_file('NV')])
    dbc.create_many(areas_qry.AREAS_COLLECTION, [dict(area) for area in areas],
                    db=dbc.TEST_DB)
    yield areas
    dbc.get_collection(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB).delete_many(
        {dbc.MONGO_ID: {'$in': [area[dbc.MONGO_ID] for area in areas]}})


def test_a_site_in_a_very_wide_county(site_type, new_site, read_raw,
                                      nevada_areas):
    """
    A site of either kind at a pharmacy's place over MAX_KM_FROM_COUNTY from
    the center of Clark County, Nevada, but near one of its areas, is
    accepted. At the center of the Nevada county farthest away, over that
    from the center and from every area, it's refused.
    """
    qry = site_type.qry
    counties = {county[counties_qry.FIPS]: county
                for county in counties_load.read_counties()}
    clark = counties[CLARK]
    center = clark[dbc.LOCATION]
    clark_areas = [area[dbc.LOCATION] for area in nevada_areas
                   if area[areas_qry.COUNTY_FIPS] == CLARK]
    wide = max((site[dbc.LOCATION] for site in read_raw(vs_load.read_sites)
                if site[vsqry.COUNTY_FIPS] == CLARK),
               key=lambda point: distance_km(point, center))
    beyond = max((county[dbc.LOCATION] for county in counties.values()
                  if county[counties_qry.STATE_FIPS]
                  == clark[counties_qry.STATE_FIPS]),
                 key=lambda point: distance_km(point, center))
    assert distance_km(wide, center) > counties_qry.MAX_KM_FROM_COUNTY
    assert not within_km(beyond, [center, *clark_areas],
                         counties_qry.MAX_KM_FROM_COUNTY)
    site = {**new_site, qry.STATE_FIPS: clark[counties_qry.STATE_FIPS],
            qry.COUNTY_FIPS: CLARK}
    resp = TEST_CLIENT.post(site_type.path, json={**site, dbc.LOCATION: wide})
    assert resp.status_code == CREATED
    resp = TEST_CLIENT.post(site_type.path,
                            json={**site, dbc.LOCATION: beyond})
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {MESSAGE: f'{dbc.LOCATION} {qry.TOO_FAR}'}


def test_an_invalid_change_is_not_made(site_type, stored_site):
    qry = site_type.qry
    before = in_database(site_type)
    changes = {qry.CAPACITY: -1}
    resp = TEST_CLIENT.put(site_path(site_type, stored_site), json=changes)
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {
        MESSAGE: reason(qry.update_site, stored_site[qry.ID], changes)}
    assert in_database(site_type) == before


@pytest.mark.parametrize('body, reason', NOT_JSON_OBJECTS)
def test_a_body_that_is_not_a_json_object(site_type, stored_site, body,
                                          reason):
    before = in_database(site_type)
    for send, path in ((TEST_CLIENT.post, site_type.path),
                       (TEST_CLIENT.put, site_path(site_type, stored_site))):
        resp = send(path, data=body, content_type='application/json')
        assert resp.status_code == BAD_REQUEST
        assert resp.get_json() == {MESSAGE: reason}
    assert in_database(site_type) == before


@pytest.mark.parametrize('name', [*NOT_STORABLE, *NOT_READABLE])
def test_a_value_that_cannot_be_used(site_type, stored_site, new_site, name):
    """
    As a number, inside the location, and as the hours. One that couldn't be
    read back is refused for that, before any check of the field it's in.
    """
    value = {**NOT_STORABLE, **NOT_READABLE}[name]
    changes = [{site_type.qry.CAPACITY: value},
               {dbc.LOCATION: {**new_site[dbc.LOCATION], 'extra': value}},
               *({field: value} for field in site_type.optional)]
    before = in_database(site_type)
    for change in changes:
        for resp in (
                TEST_CLIENT.post(site_type.path, json={**new_site, **change}),
                TEST_CLIENT.put(site_path(site_type, stored_site),
                                json=change)):
            assert resp.status_code == BAD_REQUEST
            if name in NOT_READABLE:
                assert resp.get_json() == {MESSAGE: shared.NOT_JSON}
    assert in_database(site_type) == before


def test_a_body_that_is_too_big(site_type, stored_site, new_site):
    qry = site_type.qry
    before = in_database(site_type)
    change = {qry.COUNTY_FIPS: 'x' * shared.MAX_BODY_BYTES}
    for resp in (
            TEST_CLIENT.post(site_type.path, json={**new_site, **change}),
            TEST_CLIENT.put(site_path(site_type, stored_site), json=change)):
        assert resp.status_code == REQUEST_ENTITY_TOO_LARGE
        assert resp.get_json() == {MESSAGE: shared.TOO_BIG}
    assert in_database(site_type) == before


def test_the_biggest_number_is_stored_exactly(site_type, new_site):
    site = {**new_site, site_type.qry.CAPACITY: BIGGEST_INT}
    resp = TEST_CLIENT.post(site_type.path, json=site)
    assert resp.status_code == CREATED
    added = resp.get_json()
    assert added[site_type.qry.CAPACITY] == BIGGEST_INT
    assert in_database(site_type)[added[site_type.qry.ID]] == added


def test_swagger_describes_the_fields_a_site_takes(site_type):
    resp = TEST_CLIENT.get(SWAGGER_EP)
    assert resp.status_code == OK
    model = resp.get_json()['definitions'][site_type.model.name]
    required = set(site_type.qry.FIELDS)
    optional = set(getattr(site_type.qry, 'OPTIONAL_FIELDS', ()))
    assert set(model['required']) == required
    assert set(model['properties']) == required | optional
    for field in optional:  # only a candidate site's hours
        assert ep.hours_model.name in str(model['properties'][field])
