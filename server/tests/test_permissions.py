"""
Tests for who can use each route, against the table under "Permissions" in
ARCHITECTURE.md, on the real query code and MongoDB. What a route does for
someone who can use it is tested with its other tests.
"""
from http.client import (
    BAD_REQUEST,
    FORBIDDEN,
    NO_CONTENT,
    NOT_FOUND,
    OK,
    UNAUTHORIZED,
)
from itertools import product

import pytest
from bson import ObjectId

import areas.load as areas_load
import areas.query as areas_qry
import campaigns.lifecycle as lc
import campaigns.query as cmqry
import candidate_sites.query as csqry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import deployments.query as dpqry
import mobile_units.query as muqry
import security.security as sec
import server.campaign_endpoints as campaign_ep
import server.deployment_endpoints as deployment_ep
import server.mobile_unit_endpoints as unit_ep
import server.shared as shared
import server.site_endpoints as site_ep
import vaccination_sites.query as vsqry
from access.optimizer import CAMPAIGN_ID, SELECTED_SITES
from data.checks import DAYS, END, START
from geo.points import make_point
from security.tests.architecture import (OWNER, SOMEONE_ELSE, VISITOR, WHO,
                                         read_table)
from server.endpoints import app

TEST_CLIENT = app.test_client()

MESSAGE = 'message'  # where flask-restx puts the reason for an error
SWAGGER_EP = '/swagger.json'
COUNTY = '36007'
COUNTY_QUERY = f'?{shared.COUNTY_ARG}={COUNTY}'
AREA = '36007000100'  # in that county
NAMES = {OWNER: 'planner', SOMEONE_ELSE: 'plan'}

# Every route that needs() something: what it does with which kind of item.
# <id> stands for an item's id, also where a route uses it to find another.
SITES, PLACES, UNITS, CAMPAIGNS = (
    sec.VACCINATION_SITES, sec.CANDIDATE_SITES, sec.MOBILE_UNITS,
    sec.CAMPAIGNS)
ROUTES = {
    **{(method, path): (feature, action) for feature, path in (
        (SITES, '/vaccination-sites'), (PLACES, '/candidate-sites'),
        (UNITS, '/mobile-units'), (CAMPAIGNS, '/campaigns'))
       for method, path, action in (
           ('GET', path, sec.READ), ('POST', path, sec.CREATE),
           ('GET', f'{path}/<id>', sec.READ),
           ('PUT', f'{path}/<id>', sec.UPDATE),
           ('DELETE', f'{path}/<id>', sec.DELETE))},
    ('GET', '/candidate-sites/<id>/coverage'): (PLACES, sec.READ),
    ('GET', '/areas'): (SITES, sec.READ),
    ('GET', '/access/underserved'): (SITES, sec.READ),
    ('GET', '/areas/<area_id>/access'): (SITES, sec.READ),
    ('GET', '/areas/<area_id>/nearest-provider'): (SITES, sec.READ),
    ('POST', '/campaigns/<id>/<action>'): (CAMPAIGNS, sec.UPDATE),
    ('POST', '/campaigns/<id>/optimize'): (CAMPAIGNS, sec.UPDATE),
    ('POST', '/campaigns/<id>/simulate'): (CAMPAIGNS, sec.UPDATE),
    ('GET', '/campaigns/<id>/deployment'): (CAMPAIGNS, sec.READ),
    ('GET', '/campaigns/<id>/scenarios'): (CAMPAIGNS, sec.READ),
    ('GET', '/deployments/<id>/route'): (CAMPAIGNS, sec.READ),
}
# Every other one. They show nothing that belongs to anyone.
OPEN_ROUTES = {
    ('GET', '/'), ('GET', '/hello'), ('GET', '/endpoints'), ('GET', '/states'),
    ('GET', '/states/<code>/counties'), ('GET', '/campaigns/form'),
    ('POST', '/signup'), ('POST', '/login'), ('GET', SWAGGER_EP),
    ('GET', '/swaggerui/<path:filename>'), ('GET', '/static/<path:filename>')}
WITH_AN_ID = [route for route in ROUTES if '<id>' in route[1]]

BINGHAMTON = make_point(42.0965, -75.9121)
SITE = {vsqry.NAME: 'A clinic', vsqry.ADDRESS: '', vsqry.STATE_FIPS: '36',
        vsqry.COUNTY_FIPS: COUNTY, dbc.LOCATION: BINGHAMTON,
        vsqry.CAPACITY: 250}
UNIT = {muqry.NAME: 'Van 1', muqry.DOSE_CAPACITY: 500, muqry.ACTIVE: True,
        muqry.OPERATING_WINDOW: {DAYS: ['Mon'], START: '09:00', END: '17:00'},
        muqry.BASE_LOCATION: BINGHAMTON}
CAMPAIGN = {cmqry.NAME: 'Broome flu clinics', cmqry.COUNTY_FIPS: COUNTY,
            cmqry.AVAILABLE_DOSES: 500, cmqry.FIRST_DAY: '2027-01-11',
            cmqry.LAST_DAY: '2027-01-11', cmqry.RADIUS_KM: 5,
            cmqry.OBJECTIVE: cmqry.MAX_COVERAGE}
COLLECTIONS = {SITES: vsqry.SITES_COLLECTION,
               PLACES: csqry.CANDIDATES_COLLECTION,
               UNITS: muqry.UNITS_COLLECTION,
               CAMPAIGNS: cmqry.CAMPAIGNS_COLLECTION}
NEW = {SITES: {**SITE, vsqry.ACTIVE: True},
       PLACES: {**SITE, csqry.SITE_TYPE: csqry.LIBRARY}, UNITS: UNIT,
       CAMPAIGNS: CAMPAIGN}
MISSING = {SITES: site_ep.NO_SITE, PLACES: site_ep.NO_SITE,
           UNITS: unit_ep.NO_UNIT, CAMPAIGNS: campaign_ep.NO_CAMPAIGN}


@pytest.fixture(scope='module', autouse=True)
def loaded_places():
    """The real counties and areas in the test database."""
    counties_load.load_counties(db=dbc.TEST_DB)
    areas_load.load_areas(db=dbc.TEST_DB)
    yield
    for collection in (counties_qry.COUNTIES_COLLECTION,
                       areas_qry.AREAS_COLLECTION):
        dbc.drop(collection, db=dbc.TEST_DB)


@pytest.fixture(scope='module')
def table():
    return read_table()


@pytest.fixture
def headers(log_in):
    """What each of WHO sends."""
    return {VISITOR: {}, **{who: log_in(name) for who, name in NAMES.items()}}


def drop_items():
    for collection in (*COLLECTIONS.values(), dpqry.DEPLOYMENTS_COLLECTION):
        dbc.drop(collection, db=dbc.TEST_DB)


def store(collection, doc):
    return str(dbc.create(collection, dict(doc), db=dbc.TEST_DB).inserted_id)


def store_items(owner):
    """
    Store one item of each kind for an owner, or for nobody, and return their
    ids. The campaign uses the unit, and has results.
    """
    owned = {} if owner is None else {sec.OWNER: owner}
    ids = {feature: store(COLLECTIONS[feature], {**NEW[feature], **owned})
           for feature in (SITES, PLACES, UNITS)}
    settings = {**CAMPAIGN, cmqry.UNIT_IDS: [ids[UNITS]]}
    campaign_id, results_id = ObjectId(), ObjectId()
    store(cmqry.CAMPAIGNS_COLLECTION, {
        dbc.MONGO_ID: campaign_id, **settings, **owned,
        cmqry.STATUS: lc.OPTIMIZED, cmqry.DEPLOYMENT_ID: str(results_id)})
    store(dpqry.DEPLOYMENTS_COLLECTION, {
        dbc.MONGO_ID: results_id, CAMPAIGN_ID: str(campaign_id),
        SELECTED_SITES: [], dpqry.SETTINGS: settings,
        dpqry.IS_SCENARIO: False})
    return {**ids, CAMPAIGNS: str(campaign_id), 'results': str(results_id)}


@pytest.fixture
def items(endpoints_use_test_db):
    """The ids of the owner's items, and of those that nobody owns."""
    drop_items()
    dbc.create_geo_index(vsqry.SITES_COLLECTION, db=dbc.TEST_DB)
    yield {False: store_items(NAMES[OWNER]), True: store_items(None)}
    drop_items()


def in_database():
    return [dbc.read(collection, db=dbc.TEST_DB, no_id=False)
            for collection in (*COLLECTIONS.values(),
                               dpqry.DEPLOYMENTS_COLLECTION)]


def url(route, ids):
    """The path of a route, for one of these items if it takes an id."""
    _, path = route
    feature, _ = ROUTES[route]
    if path.startswith('/deployments'):
        feature = 'results'
    path = path.replace('<id>', ids[feature]).replace('<action>', lc.APPROVE)
    return path.replace('<area_id>', AREA) + COUNTY_QUERY


def body(route, unit_id):
    """What a route takes, if anything. A campaign needs one of my units."""
    method, path = route
    feature, action = ROUTES[route]
    if action == sec.CREATE:
        return {**NEW[feature], **({cmqry.UNIT_IDS: [unit_id]}
                                   if feature == CAMPAIGNS else {})}
    if method == 'PUT':
        return {'name': 'Another name'}
    return {} if path.endswith('/simulate') else None


def send(route, path, headers, json=None, **kwargs):
    method, _ = route
    if json is not None:
        kwargs['json'] = json
    resp = TEST_CLIENT.open(path, method=method, headers=headers, **kwargs)
    return resp.status_code, resp.get_json(silent=True)  # a 204 has none


def app_routes():
    """Every route that the app really has, with <id> for an item's id."""
    routes = set()
    for rule in app.url_map.iter_rules():
        path = rule.rule
        for name in ('site_id', 'unit_id', 'campaign_id', 'deployment_id'):
            path = path.replace(f'<{name}>', '<id>')
        routes |= {(method, path) for method in rule.methods
                   - {'HEAD', 'OPTIONS'}}
    return routes


def test_every_route_is_listed_above():
    """So a new one can't be forgotten."""
    assert app_routes() == set(ROUTES) | OPEN_ROUTES
    assert not set(ROUTES) & OPEN_ROUTES


@pytest.mark.parametrize('sent', [
    {}, {'data': '{', 'content_type': 'application/json'},
    {'data': 'x' * (shared.MAX_BODY_BYTES + 1),
     'content_type': 'application/json'}, {'data': 'text'}],
    ids=['no body', 'a bad body', 'a body over 1 MB', 'not JSON'])
def test_a_visitor_has_to_log_in(items, table, sent):
    """
    For whatever the table doesn't let visitors do, before anything in the
    request is read. An unknown id, or a missing county, makes no difference.
    """
    before = in_database()
    private = [route for route, needed in ROUTES.items() if not any(
        VISITOR in table.get((needed[0], loaded, needed[1]), ())
        for loaded in (True, False))]
    assert len(private) == 22
    for route in private:
        for ids in (items[False], items[True],
                    dict.fromkeys(items[True], 'no id')):
            assert send(route, url(route, ids).partition('?')[0], {},
                        **sent) == (UNAUTHORIZED, {MESSAGE: shared.NO_LOGIN})
    assert in_database() == before


def test_a_login_that_has_ended(items, headers):
    """
    It's refused on the open routes too, so a page finds out, and before
    anything else that's wrong, such as a missing county.
    """
    before = in_database()
    ended = {name: f'{login}x' for name, login in headers[OWNER].items()}
    for route in ROUTES:
        path = url(route, items[False])
        for asked in (path, path.partition('?')[0]):
            assert send(route, asked, ended) == (
                UNAUTHORIZED, {MESSAGE: shared.BAD_LOGIN})
    assert in_database() == before


@pytest.mark.parametrize('loaded', [False, True], ids=['owned', 'loaded'])
@pytest.mark.parametrize('who', WHO)
@pytest.mark.parametrize('route', WITH_AN_ID, ids=' '.join)
def test_an_item(items, headers, table, route, who, loaded):
    """
    Whoever the table allows to can use the route. Anyone else gets a 401 if
    they have to log in, a 403 if they can see the item, and a 404 if not.
    Then nothing has changed.
    """
    feature, action = ROUTES[route]
    nobody = set()  # can do anything with a campaign or a unit without owner
    allowed = table.get((feature, loaded, action), nobody)
    can_see = table.get((feature, loaded, sec.READ), nobody)
    before = in_database()
    status, answer = send(route, url(route, items[loaded]), headers[who],
                          json=body(route, None))
    if who in allowed:
        assert status < BAD_REQUEST, answer
        return
    assert in_database() == before
    if who == VISITOR and sec.needs_login(feature, action):
        assert (status, answer) == (UNAUTHORIZED, {MESSAGE: shared.NO_LOGIN})
    elif who in can_see:
        assert (status, answer) == (FORBIDDEN, {MESSAGE: shared.LOADED})
    else:
        missing = (deployment_ep.NO_DEPLOYMENT if 'deployments' in route[1]
                   else MISSING[feature])
        assert (status, answer) == (NOT_FOUND, {MESSAGE: missing})


@pytest.mark.parametrize('route', WITH_AN_ID, ids=' '.join)
def test_someone_elses_item_looks_like_a_missing_one(items, headers, route):
    """Word for word, whatever is in the request."""
    bodies = [
        {}, {'json': {}}, {'json': {'name': 'Mine now'}},
        {'json': {'name': 5, 'nothing': []}},
        {'data': 'x' * (shared.MAX_BODY_BYTES + 1)},
        {'data': '{', 'content_type': 'application/json'}]
    before = in_database()
    unknown = {kind: str(ObjectId()) for kind in items[False]}
    visitors_too = not sec.needs_login(*ROUTES[route])
    for who, query, sent in product(
            (SOMEONE_ELSE, *([VISITOR] if visitors_too else [])),
            ('', '&version=x', '&radius=x', '&radius=1'), bodies):
        theirs, missing = (
            send(route, url(route, ids) + query, headers[who], **sent)
            for ids in (items[False], unknown))
        assert theirs == missing
        assert theirs[0] == NOT_FOUND or (
            theirs[0] == BAD_REQUEST and query == '&radius=x')
    assert in_database() == before


@pytest.mark.parametrize('who', WHO)
@pytest.mark.parametrize('route', [
    route for route, (_, action) in ROUTES.items() if action == sec.CREATE],
    ids=' '.join)
def test_adding_an_item(items, headers, table, route, who):
    """It belongs to whoever adds it."""
    feature, action = ROUTES[route]
    name = NAMES.get(who)
    unit_id = store(muqry.UNITS_COLLECTION, {**UNIT, sec.OWNER: name})
    before = in_database()
    status, answer = send(route, route[1], headers[who],
                          json=body(route, unit_id))
    if who in table[feature, False, action]:
        assert answer[sec.OWNER] == name
        assert in_database() != before
    else:
        assert (status, answer) == (UNAUTHORIZED, {MESSAGE: shared.NO_LOGIN})
        assert in_database() == before


@pytest.mark.parametrize('route', [
    ('GET', path) for path in ('/vaccination-sites', '/candidate-sites',
                               '/mobile-units', '/campaigns')], ids=' '.join)
def test_a_list(items, headers, table, route):
    """It has the items that the table lets someone see, and no others."""
    feature, action = ROUTES[route]
    for who in WHO:
        status, answer = send(route, route[1] + COUNTY_QUERY, headers[who])
        if who == VISITOR and sec.needs_login(feature, action):
            assert status == UNAUTHORIZED
            continue
        assert status == OK
        listed, = answer.values()
        assert {item['id'] for item in listed} == {
            items[loaded][feature] for loaded in (False, True)
            if who in table.get((feature, loaded, action), ())}


def test_a_persons_own_site_on_the_map(items, headers):
    """
    It gives its owner the access that nobody else sees, in each report. The
    one that nobody owns is closed.
    """
    dbc.update(vsqry.SITES_COLLECTION, dbc.id_filter(items[True][SITES]),
               {vsqry.ACTIVE: False}, db=dbc.TEST_DB)
    mine = items[False]
    area = areas_qry.get_areas(COUNTY, db=dbc.TEST_DB)[0][areas_qry.GEOID]
    dbc.update(vsqry.SITES_COLLECTION, dbc.id_filter(mine[SITES]),
               {dbc.LOCATION: areas_qry.get_access_area(
                   area, db=dbc.TEST_DB)[dbc.LOCATION]}, db=dbc.TEST_DB)

    def seen(who):
        def get(path):
            _, answer = send(('GET', path), path, headers[who])
            return answer
        areas = get(f'/areas{COUNTY_QUERY}')['Areas']
        underserved = get(f'/access/underserved{COUNTY_QUERY}')['Areas']
        assert len(areas) == len(underserved) + sum(
            area['has_access'] for area in areas)
        coverage = get(f'/candidate-sites/{items[True][PLACES]}/coverage')
        return (area in [found['id'] for found in underserved],
                get(f'/areas/{area}/access')['providers_in_range'],
                get(f'/areas/{area}/nearest-provider').get('provider_id'),
                area in coverage['area_ids'])
    assert seen(OWNER) == (False, [mine[SITES]], mine[SITES], False)
    for who in (SOMEONE_ELSE, VISITOR):
        underserved, in_range, nearest, _ = seen(who)
        assert (underserved, in_range, nearest) == (True, [], None)


def test_a_deleted_campaigns_route(items, headers):
    """If its results are still there, nobody can tell."""
    dbc.drop(cmqry.CAMPAIGNS_COLLECTION, db=dbc.TEST_DB)
    route = ('GET', '/deployments/<id>/route')
    for who in (OWNER, SOMEONE_ELSE):
        assert send(route, url(route, items[False]), headers[who]) == (
            NOT_FOUND, {MESSAGE: deployment_ep.NO_DEPLOYMENT})


def test_deleting_an_own_item(items, headers):
    """Only that one goes."""
    for feature, path in ((SITES, '/vaccination-sites'),
                          (PLACES, '/candidate-sites'),
                          (UNITS, '/mobile-units'),
                          (CAMPAIGNS, '/campaigns')):
        resp = TEST_CLIENT.delete(f'{path}/{items[False][feature]}',
                                  headers=headers[OWNER])
        assert resp.status_code == NO_CONTENT
        left, = dbc.read(COLLECTIONS[feature], db=dbc.TEST_DB, no_id=False)
        assert left[dbc.MONGO_ID] == items[True][feature]


def test_a_browser_asks_if_it_may_send_a_login(items):
    """It asks without one, and remembers the answer for two hours."""
    for method, path in ROUTES:
        resp = TEST_CLIENT.options(url((method, path), items[False]), headers={
            'Origin': 'https://vaccination-planner.vercel.app',
            'Access-Control-Request-Method': method,
            'Access-Control-Request-Headers': 'authorization,content-type'})
        assert resp.status_code == OK
        assert method in resp.headers['Access-Control-Allow-Methods']
        assert 'authorization' in resp.headers['Access-Control-Allow-Headers']
        assert resp.headers['Access-Control-Max-Age'] == '7200'


def test_swagger_says_where_a_login_is_needed():
    """And where it's only used if there's one."""
    spec = TEST_CLIENT.get(SWAGGER_EP).get_json()
    login, = spec['securityDefinitions']
    assert spec['securityDefinitions'][login]['name'] == shared.AUTHORIZATION
    documented = {}
    for path, operations in spec['paths'].items():
        for name in ('site_id', 'unit_id', 'campaign_id', 'deployment_id'):
            path = path.replace(f'{{{name}}}', '<id>')
        path = path.replace('{', '<').replace('}', '>')
        documented |= {(method.upper(), path): operation.get('security')
                       for method, operation in operations.items()
                       if method != 'parameters'}
    assert {route for route, security in documented.items()
            if security} == set(ROUTES)
    for route, needed in ROUTES.items():
        assert documented[route] == ([{login: []}] if sec.needs_login(*needed)
                                     else [{}, {login: []}])
