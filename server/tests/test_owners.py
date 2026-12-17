"""
Tests for whose each item is, with two accounts and a visitor, on the real
query code and MongoDB.
"""
from http.client import BAD_REQUEST, CREATED, OK, UNAUTHORIZED

import pytest

import areas.load as areas_load
import areas.query as areas_qry
import campaigns.query as cmqry
import candidate_sites.query as csqry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import deployments.query as dpqry
import deployments.route as route
import mobile_units.query as muqry
import server.campaign_endpoints as campaign_ep
import server.deployment_endpoints as deployment_ep
import server.mobile_unit_endpoints as unit_ep
import server.shared as shared
import server.site_endpoints as site_ep
import vaccination_sites.query as vsqry
from access.optimizer import SELECTED_SITES, SITE_ID
from data.checks import DAYS, END, START
from geo.points import make_point
from security.security import OWNER
from server.endpoints import app

TEST_CLIENT = app.test_client()

MESSAGE = 'message'  # where flask-restx puts the reason for an error
ME, SOMEONE_ELSE = 'planner', 'plan'
COUNTY = '36007'
BINGHAMTON = make_point(42.0965, -75.9121)
SITE = {
    vsqry.NAME: 'A clinic of my own', vsqry.ADDRESS: '',
    vsqry.STATE_FIPS: '36', vsqry.COUNTY_FIPS: COUNTY,
    dbc.LOCATION: BINGHAMTON, vsqry.CAPACITY: 250,
}
UNIT = {
    muqry.NAME: 'Van 1', muqry.DOSE_CAPACITY: 500, muqry.ACTIVE: True,
    muqry.OPERATING_WINDOW: {DAYS: ['Mon'], START: '09:00', END: '17:00'},
    muqry.BASE_LOCATION: BINGHAMTON,
}
CAMPAIGN = {
    cmqry.NAME: 'Broome flu clinics', cmqry.COUNTY_FIPS: COUNTY,
    cmqry.AVAILABLE_DOSES: 500, cmqry.FIRST_DAY: '2027-01-11',
    cmqry.LAST_DAY: '2027-01-11', cmqry.RADIUS_KM: 5,
}
# The path of each kind of item, its collection, the key of its list, and a
# new one. A campaign also needs a unit.
KINDS = {
    'vaccination site': (site_ep.SITES_EP, vsqry.SITES_COLLECTION,
                         site_ep.SITES_RESP, {**SITE, vsqry.ACTIVE: True}),
    'candidate site': (site_ep.CANDIDATES_EP, csqry.CANDIDATES_COLLECTION,
                       site_ep.SITES_RESP,
                       {**SITE, csqry.SITE_TYPE: csqry.LIBRARY}),
    'mobile unit': (unit_ep.UNITS_EP, muqry.UNITS_COLLECTION,
                    unit_ep.UNITS_RESP, UNIT),
    'campaign': (campaign_ep.CAMPAIGNS_EP, cmqry.CAMPAIGNS_COLLECTION,
                 campaign_ep.CAMPAIGNS_RESP, CAMPAIGN),
}


@pytest.fixture(scope='module', autouse=True)
def loaded_places():
    """The real counties and areas in the test database."""
    counties_load.load_counties(db=dbc.TEST_DB)
    areas_load.load_areas(db=dbc.TEST_DB)
    yield
    for collection in (counties_qry.COUNTIES_COLLECTION,
                       areas_qry.AREAS_COLLECTION):
        dbc.drop(collection, db=dbc.TEST_DB)


@pytest.fixture(autouse=True)
def nothing_added(endpoints_use_test_db):
    """Start without any item, and drop what the test stores."""
    collections = [dpqry.DEPLOYMENTS_COLLECTION,
                   *(collection for _, collection, _, _ in KINDS.values())]
    for collection in collections:
        dbc.drop(collection, db=dbc.TEST_DB)
    dbc.create_geo_index(vsqry.SITES_COLLECTION, db=dbc.TEST_DB)
    yield
    for collection in collections:
        dbc.drop(collection, db=dbc.TEST_DB)


@pytest.fixture
def headers(log_in):
    """What each person sends. A visitor sends nothing."""
    return {ME: log_in(ME), SOMEONE_ELSE: log_in(SOMEONE_ELSE), None: {}}


@pytest.fixture
def new_item(headers):
    """A function that gives a new item of a kind, for one person to add."""
    def new(kind, who):
        _, _, _, item = KINDS[kind]
        if kind == 'campaign':
            unit = post('mobile unit', UNIT, headers[who])[1]
            return {**item, cmqry.UNIT_IDS: [unit[muqry.ID]]}
        return item
    return new


def post(kind, item, sent):
    resp = TEST_CLIENT.post(KINDS[kind][0], json=item, headers=sent)
    return resp.status_code, resp.get_json()


def listed(kind, sent):
    """The ids in a list, as one person sees it."""
    path, _, key, _ = KINDS[kind]
    resp = TEST_CLIENT.get(path, headers=sent,
                           query_string={shared.COUNTY_ARG: COUNTY})
    assert resp.status_code == OK
    return [item[muqry.ID] for item in resp.get_json()[key]]


@pytest.mark.parametrize('kind', KINDS)
def test_whoever_adds_it_owns_it(headers, new_item, kind):
    """Only they find it in their list. A visitor has none of the others."""
    _, collection, _, _ = KINDS[kind]
    for who in (ME, SOMEONE_ELSE):
        status, added = post(kind, new_item(kind, who), headers[who])
        assert status == CREATED
        assert added[OWNER] == who
        stored = dbc.read_one(collection, dbc.id_filter(added[muqry.ID]),
                              db=dbc.TEST_DB)
        assert stored[OWNER] == who
        assert listed(kind, headers[who]) == [added[muqry.ID]]
    if 'site' in kind:
        assert listed(kind, headers[None]) == []


@pytest.mark.parametrize('kind', KINDS)
@pytest.mark.parametrize('owner', [ME, SOMEONE_ELSE, None])
def test_nobody_can_name_an_owner(headers, new_item, kind, owner):
    """Not even themselves, neither for a new item nor in an edit."""
    path, collection, _, _ = KINDS[kind]
    item = new_item(kind, ME)
    _, added = post(kind, item, headers[ME])
    before = dbc.read(collection, db=dbc.TEST_DB)
    status, answer = post(kind, {**item, OWNER: owner}, headers[ME])
    assert (status, answer) == (
        BAD_REQUEST, {MESSAGE: f"Unknown fields: ['{OWNER}']"})
    resp = TEST_CLIENT.put(f'{path}/{added[muqry.ID]}', json={OWNER: owner},
                           headers=headers[ME])
    assert (resp.status_code, resp.get_json()) == (status, answer)
    assert dbc.read(collection, db=dbc.TEST_DB) == before


@pytest.mark.parametrize('kind', KINDS)
def test_a_login_that_has_ended(headers, new_item, kind):
    """Nothing is added, and nothing is listed either."""
    path, collection, _, _ = KINDS[kind]
    item = new_item(kind, ME)
    sent = {shared.AUTHORIZATION: headers[ME][shared.AUTHORIZATION] + 'x'}
    for resp in (TEST_CLIENT.post(path, json=item, headers=sent),
                 TEST_CLIENT.get(path, headers=sent,
                                 query_string={shared.COUNTY_ARG: COUNTY})):
        assert (resp.status_code, resp.get_json()) == (
            UNAUTHORIZED, {MESSAGE: shared.BAD_LOGIN})
    assert dbc.read(collection, db=dbc.TEST_DB) == []


def test_a_campaign_uses_its_owners_sites_and_units(headers, new_item):
    """From the plan to the route, and nobody else's change either."""
    plans = {}
    for who in (ME, SOMEONE_ELSE):
        _, campaign = post('campaign', new_item('campaign', who), headers[who])
        plans[who] = deployment_ep.OPTIMIZE_EP.replace(
            campaign_ep.CAMPAIGN_ID, f'/{campaign[cmqry.ID]}')
    _, site = post('candidate site', new_item('candidate site', ME),
                   headers[ME])
    for who, chosen in ((ME, [site[csqry.ID]]), (SOMEONE_ELSE, [])):
        resp = TEST_CLIENT.post(plans[who], headers=headers[who])
        assert resp.status_code == CREATED
        results = resp.get_json()
        assert [pick[SITE_ID] for pick in results[SELECTED_SITES]] == chosen
        planned = TEST_CLIENT.get(deployment_ep.ROUTE_EP.replace(
            deployment_ep.DEPLOYMENT_ID, f'/{results[dpqry.ID]}'),
            headers=headers[who]).get_json()
        unit_route, = planned[route.ROUTES]
        assert unit_route[route.UNIT][OWNER] == who
        assert len(unit_route[route.VISITS]) == len(chosen)
