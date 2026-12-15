"""
Tests for the endpoints that optimize a campaign and show its results, on
the real query code, areas and sites. deployments/tests checks that the
results are right; these check what the API answers and saves.
"""
from http.client import (
    BAD_REQUEST,
    CONFLICT,
    CREATED,
    NO_CONTENT,
    NOT_FOUND,
    OK,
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
import server.campaign_endpoints as campaign_ep
import server.deployment_endpoints as ep
import vaccination_sites.load as vs_load
import vaccination_sites.query as vsqry
from access.optimizer import CAMPAIGN_ID, SELECTED_SITES
from server.endpoints import app

TEST_CLIENT = app.test_client()

MESSAGE = 'message'  # where flask-restx puts the reason for an error
SWAGGER_EP = '/swagger.json'
NOT_AN_ID = 'not-an-id'
NEW = {
    cmqry.NAME: 'Broome flu clinics',
    cmqry.COUNTY_FIPS: '36007',
    cmqry.AVAILABLE_DOSES: 1500,
    cmqry.MOBILE_UNITS: 3,
    cmqry.MAX_SITES: 6,
    cmqry.RADIUS_KM: 5,
    cmqry.OBJECTIVE: cmqry.MAX_COVERAGE,
}
FEWER_DOSES = {cmqry.AVAILABLE_DOSES: 500}
PLACES = (counties_qry.COUNTIES_COLLECTION, areas_qry.AREAS_COLLECTION,
          vsqry.SITES_COLLECTION, csqry.CANDIDATES_COLLECTION)
PLANS = (cmqry.CAMPAIGNS_COLLECTION, dpqry.DEPLOYMENTS_COLLECTION)


@pytest.fixture(scope='module', autouse=True)
def loaded_places():
    """The real counties, areas and sites in the test database."""
    counties_load.load_counties(db=dbc.TEST_DB)
    areas_load.load_areas(db=dbc.TEST_DB)
    vs_load.load_sites(db=dbc.TEST_DB)
    cs_load.load_candidates(db=dbc.TEST_DB)
    yield
    for collection in PLACES:
        dbc.drop(collection, db=dbc.TEST_DB)


@pytest.fixture(autouse=True)
def no_plans(endpoints_use_test_db):
    """Start with no campaigns or deployments, and drop any stored."""
    for collection in PLANS:
        dbc.drop(collection, db=dbc.TEST_DB)
    yield
    for collection in PLANS:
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
    doc = {**NEW, cmqry.STATUS: status, cmqry.DEPLOYMENT_ID: None, **fields}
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
    older = {**NEW, cmqry.STATUS: lc.DRAFT}
    older = dbc.create(cmqry.CAMPAIGNS_COLLECTION, older,
                       db=dbc.TEST_DB).inserted_id
    for campaign_id in (store()[cmqry.ID], edited, older):
        assert refused(get_results(campaign_id), NOT_FOUND, ep.NO_RESULTS)


@pytest.mark.parametrize('campaign_id', [NOT_AN_ID, str(ObjectId())])
def test_an_id_with_no_campaign(campaign_id):
    """A malformed id, and a well-formed one no campaign has."""
    campaign = store()
    for send in (post_optimize, get_results):
        assert refused(send(campaign_id), NOT_FOUND, ep.NO_CAMPAIGN)
    assert in_database() == [[campaign], []]


def test_someone_edits_it_while_the_optimizer_runs(monkeypatch):
    """Their edit is kept, and the results aren't."""
    campaign = store()
    run = optimize.optimize

    def run_meanwhile(*args):
        dbc.update(cmqry.CAMPAIGNS_COLLECTION,
                   dbc.id_filter(campaign[cmqry.ID]), FEWER_DOSES,
                   db=dbc.TEST_DB)
        return run(*args)
    monkeypatch.setattr(optimize, 'optimize', run_meanwhile)
    resp = post_optimize(campaign[cmqry.ID])
    assert refused(resp, CONFLICT, cmqry.CHANGED)
    assert in_database() == [[{**campaign, **FEWER_DOSES}], []]


def test_a_stored_setting_that_cannot_be_used():
    """The API never stores one, but someone could by hand."""
    campaign = store(**{cmqry.RADIUS_KM: 0})
    with pytest.raises(ValueError) as reason:
        cmqry.check_settings(campaign, db=dbc.TEST_DB)
    resp = post_optimize(campaign[cmqry.ID])
    assert refused(resp, BAD_REQUEST, str(reason.value))
    assert in_database() == [[campaign], []]


def test_a_campaign_from_start_to_finish():
    """Its results stay the same until it's deleted, and go with it."""
    created = TEST_CLIENT.post(campaign_ep.CAMPAIGNS_EP, json=NEW)
    campaign_id = created.get_json()[cmqry.ID]
    results = post_optimize(campaign_id).get_json()
    for action in (lc.APPROVE, lc.DEPLOY, lc.ARCHIVE):
        resp = TEST_CLIENT.post(f'{path(campaign_id)}/{action}')
        assert resp.status_code == OK
        assert resp.get_json()[cmqry.DEPLOYMENT_ID] == results[dpqry.ID]
        assert get_results(campaign_id).get_json() == results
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
