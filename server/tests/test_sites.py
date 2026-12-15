"""
Tests for the site endpoints, on the real query code and MongoDB.

Expected sites come from the raw source files or are read directly from
MongoDB, never through the query functions the endpoints use.
"""
import json
from collections import namedtuple
from http.client import BAD_REQUEST, CREATED, NO_CONTENT, NOT_FOUND, OK

import pytest
from bson import ObjectId

import areas.load as areas_load
import areas.query as areas_qry
import candidate_sites.load as cs_load
import candidate_sites.query as csqry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import server.endpoints as ep
import vaccination_sites.load as vs_load
import vaccination_sites.query as vsqry

TEST_CLIENT = ep.app.test_client()

# path: the endpoint; read_sites: reads the raw files; model: in Swagger
SiteType = namedtuple('SiteType', 'path qry collection read_sites model')
SITE_TYPES = [
    SiteType(ep.SITES_EP, vsqry, vsqry.SITES_COLLECTION, vs_load.read_sites,
             ep.new_vaccination_site_model),
    SiteType(ep.CANDIDATES_EP, csqry, csqry.CANDIDATES_COLLECTION,
             cs_load.read_candidates, ep.new_candidate_site_model),
]

MESSAGE = 'message'  # where flask-restx puts the reason for an error
SWAGGER_EP = '/swagger.json'
NOT_AN_ID = 'not-an-id'
NOT_JSON_OBJECTS = ['null', '[]', '"text"', '{']


@pytest.fixture(scope='module', params=SITE_TYPES, ids=lambda t: t.path)
def site_type(request):
    return request.param


@pytest.fixture(scope='module')
def raw_sites(site_type, read_raw):
    """Every site in the raw files, all of them in the test database."""
    sites = read_raw(site_type.read_sites)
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
def only_raw_sites_stay(site_type, raw_sites, endpoints_use_test_db):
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
    """A copy of a real site, stored without using the API."""
    site_id = dbc.create(site_type.collection, dict(new_site),
                         db=dbc.TEST_DB).inserted_id
    return {**new_site, site_type.qry.ID: str(site_id)}


def in_database(site_type):
    """Every stored site as the API should show it, keyed by id."""
    sites = {}
    for site in dbc.read(site_type.collection, db=dbc.TEST_DB, no_id=False):
        site_id = site.pop(dbc.MONGO_ID)
        sites[site_id] = {**site, site_type.qry.ID: site_id}
    return sites


def listed(site_type, county=None):
    """The sites the list endpoint gives, checked to have their own ids."""
    query = {ep.COUNTY_ARG: county} if county else {}
    resp = TEST_CLIENT.get(site_type.path, query_string=query)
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


def test_list_gives_every_site_in_the_raw_files(site_type, raw_sites):
    assert (comparable(listed(site_type), site_type.qry)
            == comparable(raw_sites, site_type.qry))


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


def test_get_a_site(site_type, stored_site):
    resp = TEST_CLIENT.get(site_path(site_type, stored_site))
    assert resp.status_code == OK
    assert resp.get_json() == stored_site


def test_add_a_site(site_type, new_site):
    before = in_database(site_type)
    resp = TEST_CLIENT.post(site_type.path, json=new_site)
    assert resp.status_code == CREATED
    added = resp.get_json()
    site_id = added[site_type.qry.ID]
    assert added == {**new_site, site_type.qry.ID: site_id}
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


def test_an_invalid_change_is_not_made(site_type, stored_site):
    qry = site_type.qry
    before = in_database(site_type)
    changes = {qry.CAPACITY: -1}
    resp = TEST_CLIENT.put(site_path(site_type, stored_site), json=changes)
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {
        MESSAGE: reason(qry.update_site, stored_site[qry.ID], changes)}
    assert in_database(site_type) == before


@pytest.mark.parametrize('body', NOT_JSON_OBJECTS)
def test_a_body_that_is_not_a_json_object(site_type, stored_site, body):
    before = in_database(site_type)
    for send, path in ((TEST_CLIENT.post, site_type.path),
                       (TEST_CLIENT.put, site_path(site_type, stored_site))):
        resp = send(path, data=body, content_type='application/json')
        assert resp.status_code == BAD_REQUEST
    assert in_database(site_type) == before


def test_swagger_describes_the_fields_a_site_takes(site_type):
    resp = TEST_CLIENT.get(SWAGGER_EP)
    assert resp.status_code == OK
    model = resp.get_json()['definitions'][site_type.model.name]
    required = set(site_type.qry.FIELDS)
    optional = set(getattr(site_type.qry, 'OPTIONAL_FIELDS', ()))
    assert set(model['required']) == required
    assert set(model['properties']) == required | optional
