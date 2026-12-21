"""
Tests for the endpoints that optimize a campaign, try scenarios of it and
show the results and their routes, on the real query code, areas and sites.
deployments/tests checks that the results and routes are right; these check
what the API answers and saves.
"""
from http.client import (
    BAD_REQUEST,
    CONFLICT,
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
import campaigns.lifecycle as lc
import campaigns.query as cmqry
import candidate_sites.load as cs_load
import candidate_sites.query as csqry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import deployments.optimize as optimize
import deployments.query as dpqry
import deployments.route as route
import mobile_units.query as muqry
import server.campaign_endpoints as campaign_ep
import server.deployment_endpoints as ep
import server.mobile_unit_endpoints as unit_ep
import server.shared as shared
import vaccination_sites.load as vs_load
import vaccination_sites.query as vsqry
from access.optimizer import CAMPAIGN_ID, SELECTED_SITES
from data.checks import DAYS, END, START
from geo.points import make_point
from security.security import OWNER
from server.endpoints import app

TEST_CLIENT = app.test_client()
ME = 'planner'

MESSAGE = 'message'  # where flask-restx puts the reason for an error
SWAGGER_EP = '/swagger.json'
NOT_AN_ID = 'not-an-id'
UNIT, OTHER_UNIT = str(ObjectId()), str(ObjectId())
NEW = {
    cmqry.NAME: 'Broome flu clinics',
    cmqry.COUNTY_FIPS: '36007',
    cmqry.AVAILABLE_DOSES: 1500,
    cmqry.UNIT_IDS: [UNIT, OTHER_UNIT],
    cmqry.FIRST_DAY: '2027-01-11',  # a Monday
    cmqry.LAST_DAY: '2027-01-13',
    cmqry.RADIUS_KM: 5,
    cmqry.OBJECTIVE: cmqry.MAX_COVERAGE,
}
FEWER_DOSES = {cmqry.AVAILABLE_DOSES: 500}
# Two of them can visit two sites each, on Monday and Tuesday
UNIT_FIELDS = {
    muqry.NAME: 'Van 1',
    muqry.DOSE_CAPACITY: 500,
    muqry.ACTIVE: True,
    muqry.OPERATING_WINDOW: {DAYS: ['Mon', 'Tue'], START: '09:00',
                             END: '17:00'},
    muqry.BASE_LOCATION: make_point(42.0965, -75.9121),  # Binghamton
}
PLACES = (counties_qry.COUNTIES_COLLECTION, areas_qry.AREAS_COLLECTION,
          vsqry.SITES_COLLECTION, csqry.CANDIDATES_COLLECTION)
PLANS = (cmqry.CAMPAIGNS_COLLECTION, dpqry.DEPLOYMENTS_COLLECTION)


@pytest.fixture(scope='module', autouse=True)
def loaded_places():
    """The real counties, areas and sites in the test database."""
    counties_load.load_counties(db=dbc.TEST_DB)
    areas_load.load_areas(db=dbc.TEST_DB)
    vs_load.load_sites(db=dbc.TEST_DB, codes=areas_load.TEST_STATES)
    cs_load.load_candidates(db=dbc.TEST_DB, codes=areas_load.TEST_STATES)
    yield
    for collection in PLACES:
        dbc.drop(collection, db=dbc.TEST_DB)


@pytest.fixture(autouse=True)
def no_plans(logged_in):
    """
    Start with no campaigns or deployments, and with two mobile units. Drop
    them, and any the test stores.
    """
    for collection in (*PLANS, muqry.UNITS_COLLECTION):
        dbc.drop(collection, db=dbc.TEST_DB)
    for unit_id in (UNIT, OTHER_UNIT):
        dbc.create(muqry.UNITS_COLLECTION,
                   {dbc.MONGO_ID: ObjectId(unit_id), **UNIT_FIELDS,
                    OWNER: ME},
                   db=dbc.TEST_DB)
    yield
    for collection in (*PLANS, muqry.UNITS_COLLECTION):
        dbc.drop(collection, db=dbc.TEST_DB)


def in_database():
    """The stored campaigns, then the deployments, each with its id."""
    stored = [dbc.read(collection, db=dbc.TEST_DB, no_id=False)
              for collection in PLANS]
    for docs in stored:
        for doc in docs:
            doc[dpqry.ID] = doc.pop(dbc.MONGO_ID)
    return stored


def store(status=lc.DRAFT, **fields):
    """Store a campaign without using the API."""
    doc = {**NEW, OWNER: ME, cmqry.STATUS: status, cmqry.DEPLOYMENT_ID: None,
           **fields}
    campaign_id = dbc.create(cmqry.CAMPAIGNS_COLLECTION, dict(doc),
                             db=dbc.TEST_DB).inserted_id
    return {**doc, cmqry.ID: str(campaign_id)}


def path(campaign_id, endpoint=campaign_ep.CAMPAIGNS_EP
         + campaign_ep.CAMPAIGN_ID):
    return endpoint.replace(campaign_ep.CAMPAIGN_ID, f'/{campaign_id}')


def post_optimize(campaign_id):
    return TEST_CLIENT.post(path(campaign_id, ep.OPTIMIZE_EP))


def get_results(campaign_id):
    return TEST_CLIENT.get(path(campaign_id, ep.DEPLOYMENT_EP))


def post_simulate(campaign_id, changes=FEWER_DOSES):
    return TEST_CLIENT.post(path(campaign_id, ep.SIMULATE_EP), json=changes)


def get_scenarios(campaign_id):
    return TEST_CLIENT.get(path(campaign_id, ep.SCENARIOS_EP))


def get_route(deployment_id):
    return TEST_CLIENT.get(ep.ROUTE_EP.replace(ep.DEPLOYMENT_ID,
                                               f'/{deployment_id}'))


def refused(resp, status, message):
    return resp.status_code == status and resp.get_json() == {MESSAGE: message}


@pytest.mark.parametrize('status', lc.STATE_TABLE)
def test_optimize_in_every_state(status):
    """It's saved or refused, as the campaign says beforehand."""
    campaign = store(status)
    campaign_id = campaign[cmqry.ID]
    actions = TEST_CLIENT.get(path(campaign_id)).get_json()[
        campaign_ep.ACTIONS]
    resp = post_optimize(campaign_id)
    if lc.OPTIMIZE in lc.STATE_TABLE[status]:
        assert lc.OPTIMIZE in actions
        assert resp.status_code == CREATED
        results = resp.get_json()
        assert in_database() == [
            [{**campaign, cmqry.STATUS: lc.OPTIMIZED,
              cmqry.DEPLOYMENT_ID: results[dpqry.ID]}], [results]]
    else:
        assert lc.OPTIMIZE not in actions
        with pytest.raises(lc.ConflictError) as reason:
            lc.next_status(status, lc.OPTIMIZE)
        assert refused(resp, CONFLICT, str(reason.value))
        assert in_database() == [[campaign], []]


def test_the_results():
    """Both endpoints give them, with the fields Swagger does."""
    campaign_id = store()[cmqry.ID]
    results = post_optimize(campaign_id).get_json()
    resp = get_results(campaign_id)
    assert resp.status_code == OK
    assert resp.get_json() == results
    assert set(results) == set(ep.deployment_model)
    assert set(results['metrics']) == set(ep.metrics_model)
    assert set(results[dpqry.SETTINGS]) == set(ep.settings_model)
    assert results[SELECTED_SITES]
    for site in results[SELECTED_SITES]:
        assert set(site) == set(ep.selected_site_model)
    assert results[CAMPAIGN_ID] == campaign_id


def test_a_draft_has_no_results():
    """A new one, one edited since, and one from before there were any."""
    edited = store()[cmqry.ID]
    post_optimize(edited)
    assert TEST_CLIENT.put(path(edited), json=FEWER_DOSES).status_code == OK
    older = {**NEW, OWNER: ME, cmqry.STATUS: lc.DRAFT}
    older = dbc.create(cmqry.CAMPAIGNS_COLLECTION, older,
                       db=dbc.TEST_DB).inserted_id
    for campaign_id in (store()[cmqry.ID], edited, older):
        assert refused(get_results(campaign_id), NOT_FOUND, ep.NO_RESULTS)


@pytest.mark.parametrize('campaign_id', [NOT_AN_ID, str(ObjectId())])
def test_an_id_with_no_campaign(campaign_id):
    """A malformed id, and a well-formed one no campaign has."""
    campaign = store()
    for send in (post_optimize, get_results, post_simulate, get_scenarios):
        assert refused(send(campaign_id), NOT_FOUND, ep.NO_CAMPAIGN)
    assert in_database() == [[campaign], []]


def test_someone_edits_it_while_the_optimizer_runs(monkeypatch):
    """Their edit is kept, and the results aren't."""
    campaign = store()
    run = optimize.simulate

    def run_meanwhile(*args):
        dbc.update(cmqry.CAMPAIGNS_COLLECTION,
                   dbc.id_filter(campaign[cmqry.ID]), FEWER_DOSES,
                   db=dbc.TEST_DB)
        return run(*args)
    monkeypatch.setattr(optimize, 'simulate', run_meanwhile)
    resp = post_optimize(campaign[cmqry.ID])
    assert refused(resp, CONFLICT, cmqry.CHANGED)
    assert in_database() == [[{**campaign, **FEWER_DOSES}], []]


def test_optimize_the_version_that_was_shown():
    """The current one works. test_campaigns.py tries an older one."""
    campaign_id = store()[cmqry.ID]
    for _ in range(2):  # a draft, then one that already has results
        shown = TEST_CLIENT.get(path(campaign_id)).get_json()
        resp = TEST_CLIENT.post(
            f'{path(campaign_id, ep.OPTIMIZE_EP)}'
            f'?{campaign_ep.VERSION}={shown[campaign_ep.VERSION]}')
        assert resp.status_code == CREATED


def test_a_stored_setting_that_cannot_be_used():
    """The API never stores one, but someone could by hand."""
    campaign = store(**{cmqry.RADIUS_KM: 0})
    with pytest.raises(ValueError) as reason:
        cmqry.check_settings(campaign, db=dbc.TEST_DB)
    resp = post_optimize(campaign[cmqry.ID])
    assert refused(resp, BAD_REQUEST, str(reason.value))
    assert in_database() == [[campaign], []]


def test_scenarios():
    """They are listed oldest first, and editing the campaign keeps them."""
    campaign_id, other_id = store()[cmqry.ID], store()[cmqry.ID]
    results = post_optimize(campaign_id).get_json()
    resp = get_scenarios(campaign_id)
    assert resp.status_code == OK
    assert resp.get_json() == {ep.SCENARIOS_RESP: []}
    scenarios = []
    for changes in (FEWER_DOSES, {cmqry.RADIUS_KM: 2.5}, {}):
        resp = post_simulate(campaign_id, changes)
        assert resp.status_code == CREATED
        scenarios.append(resp.get_json())
        assert set(scenarios[-1]) == set(ep.deployment_model)
        assert set(scenarios[-1][dpqry.SETTINGS]) == set(ep.settings_model)
    post_simulate(other_id)
    assert get_results(campaign_id).get_json() == results
    TEST_CLIENT.put(path(campaign_id), json={cmqry.UNIT_IDS: [UNIT]})
    assert get_scenarios(campaign_id).get_json() == {
        ep.SCENARIOS_RESP: scenarios}


@pytest.mark.parametrize('changes', [
    {'max_sites': 1}, {cmqry.RADIUS_KM: 0}, {cmqry.UNIT_IDS: [NOT_AN_ID]},
    {cmqry.LAST_DAY: '2027-01-10'},
    {cmqry.AVAILABLE_DOSES: 2 ** 63}, {ep.optimizer.UNAVAILABLE_SITE_IDS: 5}],
    ids=str)
def test_a_change_that_cannot_be_made(changes):
    campaign = store()
    with pytest.raises(ValueError) as reason:
        optimize.simulate_campaign(campaign, changes, db=dbc.TEST_DB)
    resp = post_simulate(campaign[cmqry.ID], changes)
    assert refused(resp, BAD_REQUEST, str(reason.value))
    assert in_database() == [[campaign], []]


@pytest.mark.parametrize('body, status, message', [
    ('[]', BAD_REQUEST, shared.NOT_AN_OBJECT),
    ('{"radius_km": NaN}', BAD_REQUEST, shared.NOT_JSON),
    ('x' * (shared.MAX_BODY_BYTES + 1), REQUEST_ENTITY_TOO_LARGE,
     shared.TOO_BIG),
], ids=['a list', 'NaN', 'too big'])
def test_a_body_that_cannot_be_used(body, status, message):
    campaign = store()
    resp = TEST_CLIENT.post(path(campaign[cmqry.ID], ep.SIMULATE_EP),
                            data=body, content_type='application/json')
    assert refused(resp, status, message)
    assert in_database() == [[campaign], []]


def test_the_routes_of_results_and_of_a_scenario():
    """
    With the fields Swagger gives them, also for sites left over once a unit
    has broken down. Asking for one saves nothing.
    """
    campaign_id = store()[cmqry.ID]
    deployments = [post_optimize(campaign_id).get_json(),
                   post_simulate(campaign_id, {}).get_json()]
    resp = TEST_CLIENT.put(f'{unit_ep.UNITS_EP}/{OTHER_UNIT}',
                           json={muqry.ACTIVE: False})
    assert resp.status_code == OK
    for deployment in deployments:
        before = in_database()
        resp = get_route(deployment[dpqry.ID])
        assert resp.status_code == OK
        planned = resp.get_json()
        assert planned == route.plan_route(deployment, ME, db=dbc.TEST_DB)
        assert set(planned) == set(ep.route_model)
        unit_route, = planned[route.ROUTES]
        assert set(unit_route) == set(ep.unit_route_model)
        assert set(unit_route[route.UNIT]) == set(unit_ep.unit_model)
        assert unit_route[route.VISITS] and planned[route.UNASSIGNED]
        for visit in unit_route[route.VISITS]:
            assert set(visit) == set(ep.visit_model)
        for site in planned[route.UNASSIGNED]:
            assert set(site) == set(ep.unassigned_site_model)
        assert in_database() == before


def test_the_routes_once_the_campaign_is_edited():
    """
    A scenario's stays the same, since it uses the settings it came from. The
    old results are gone, and their route with them.
    """
    campaign_id = store()[cmqry.ID]
    older = post_optimize(campaign_id).get_json()
    scenario = post_simulate(campaign_id, {}).get_json()
    planned = get_route(scenario[dpqry.ID]).get_json()
    assert all(unit[route.VISITS] for unit in planned[route.ROUTES])
    resp = TEST_CLIENT.put(path(campaign_id), json={cmqry.UNIT_IDS: [UNIT]})
    assert resp.status_code == OK
    newer = post_optimize(campaign_id).get_json()
    assert len(get_route(newer[dpqry.ID]).get_json()[route.ROUTES]) == 1
    assert len(planned[route.ROUTES]) == 2
    assert get_route(scenario[dpqry.ID]).get_json() == planned
    assert refused(get_route(older[dpqry.ID]), NOT_FOUND, ep.NO_DEPLOYMENT)


@pytest.mark.parametrize('deployment_id', [NOT_AN_ID, str(ObjectId())])
def test_an_id_with_no_deployment(deployment_id):
    """A malformed id, and a well-formed one no deployment has."""
    post_optimize(store()[cmqry.ID])
    assert refused(get_route(deployment_id), NOT_FOUND, ep.NO_DEPLOYMENT)


def test_a_campaign_from_start_to_finish():
    """
    Its results stay the same until it's deleted. They go with it, and so
    does its scenario.
    """
    created = TEST_CLIENT.post(campaign_ep.CAMPAIGNS_EP, json=NEW)
    campaign_id = created.get_json()[cmqry.ID]
    results = post_optimize(campaign_id).get_json()
    for action in (lc.APPROVE, lc.DEPLOY, lc.ARCHIVE):
        resp = TEST_CLIENT.post(f'{path(campaign_id)}/{action}')
        assert resp.status_code == OK
        assert resp.get_json()[cmqry.DEPLOYMENT_ID] == results[dpqry.ID]
        assert get_results(campaign_id).get_json() == results
    assert post_simulate(campaign_id).status_code == CREATED
    assert TEST_CLIENT.delete(path(campaign_id)).status_code == NO_CONTENT
    assert refused(get_results(campaign_id), NOT_FOUND, ep.NO_CAMPAIGN)
    assert in_database() == [[], []]


def test_swagger_describes_the_results():
    paths = TEST_CLIENT.get(SWAGGER_EP).get_json()['paths']
    model = {'$ref': f'#/definitions/{ep.deployment_model.name}'}
    optimizing = paths['/campaigns/{campaign_id}/optimize']['post']
    assert optimizing['responses'][str(CREATED)]['schema'] == model
    reading = paths['/campaigns/{campaign_id}/deployment']['get']
    assert reading['responses'][str(OK)]['schema'] == model


def test_swagger_describes_a_route():
    paths = TEST_CLIENT.get(SWAGGER_EP).get_json()['paths']
    answers = paths['/deployments/{deployment_id}/route']['get']['responses']
    assert answers[str(OK)]['schema'] == {
        '$ref': f'#/definitions/{ep.route_model.name}'}
    assert str(NOT_FOUND) in answers


def test_swagger_describes_a_scenario():
    """Every setting it can change, and none is needed."""
    spec = TEST_CLIENT.get(SWAGGER_EP).get_json()
    changes = spec['definitions'][ep.changes_model.name]
    assert set(changes['properties']) == set(optimize.CAN_CHANGE)
    assert 'required' not in changes
    simulating = spec['paths']['/campaigns/{campaign_id}/simulate']['post']
    assert [param['schema'] for param in simulating['parameters']
            if param['in'] == 'body'] == [
                {'$ref': f'#/definitions/{ep.changes_model.name}'}]
    assert str(CREATED) in simulating['responses']
