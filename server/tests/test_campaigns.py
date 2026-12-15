"""
Tests for the campaign endpoints, on the real query code and MongoDB. What
is stored is read directly from the database. campaigns/tests checks every
rule; these check what the API answers.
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
import data.db_connect as dbc
import server.campaign_endpoints as ep
import server.shared as shared
from server.endpoints import app

TEST_CLIENT = app.test_client()

MESSAGE = 'message'  # where flask-restx puts the reason for an error
SWAGGER_EP = '/swagger.json'
NOT_AN_ID = 'not-an-id'
NEW = {
    cmqry.NAME: 'Broome flu clinics',
    cmqry.COUNTY_FIPS: '36007',
    cmqry.AVAILABLE_DOSES: 1000,
    cmqry.MOBILE_UNITS: 3,
    cmqry.MAX_SITES: 4,
    cmqry.RADIUS_KM: 2.5,
    cmqry.OBJECTIVE: cmqry.MAX_COVERAGE,
}
MORE_DOSES = {cmqry.AVAILABLE_DOSES: 2000}
INVALID = {cmqry.AVAILABLE_DOSES: -1}


@pytest.fixture(scope='module', autouse=True)
def loaded_areas():
    """The real areas in the test database, dropped afterwards."""
    areas_load.load_areas(db=dbc.TEST_DB)
    yield
    dbc.drop(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture(autouse=True)
def no_campaigns(endpoints_use_test_db):
    """Start with no campaigns, and drop any the test stores."""
    dbc.drop(cmqry.CAMPAIGNS_COLLECTION, db=dbc.TEST_DB)
    yield
    dbc.drop(cmqry.CAMPAIGNS_COLLECTION, db=dbc.TEST_DB)


def in_database():
    """Every stored campaign as the API should show it, keyed by id."""
    campaigns = {}
    for doc in dbc.read(cmqry.CAMPAIGNS_COLLECTION, db=dbc.TEST_DB,
                        no_id=False):
        campaign_id = doc.pop(dbc.MONGO_ID)
        campaigns[campaign_id] = {**doc, cmqry.ID: campaign_id}
    return campaigns


def store(status=lc.DRAFT):
    """Store a campaign without using the API."""
    doc = {**NEW, cmqry.STATUS: status}
    campaign_id = dbc.create(cmqry.CAMPAIGNS_COLLECTION, dict(doc),
                             db=dbc.TEST_DB).inserted_id
    return {**doc, cmqry.ID: str(campaign_id)}


def path(campaign):
    return f'{ep.CAMPAIGNS_EP}/{campaign[cmqry.ID]}'


def reason(error, function, *args):
    """Why a query function refuses these arguments."""
    with pytest.raises(error) as raised:
        function(*args, db=dbc.TEST_DB)
    return str(raised.value)


def test_list_campaigns():
    resp = TEST_CLIENT.get(ep.CAMPAIGNS_EP)
    assert resp.status_code == OK
    assert resp.get_json() == {ep.CAMPAIGNS_RESP: []}
    stored = [store(status) for status in lc.STATE_TABLE]
    resp = TEST_CLIENT.get(ep.CAMPAIGNS_EP)
    assert resp.get_json() == {ep.CAMPAIGNS_RESP: stored}


def test_get_a_campaign():
    store()
    campaign = store(lc.APPROVED)
    resp = TEST_CLIENT.get(path(campaign))
    assert resp.status_code == OK
    assert resp.get_json() == campaign


def test_create_a_campaign():
    resp = TEST_CLIENT.post(ep.CAMPAIGNS_EP, json=NEW)
    assert resp.status_code == CREATED
    created = resp.get_json()
    campaign_id = created[cmqry.ID]
    assert created == {**NEW, cmqry.STATUS: lc.DRAFT, cmqry.ID: campaign_id}
    assert in_database() == {campaign_id: created}


def test_edit_a_campaign():
    """Only the fields sent change, and the status goes back to Draft."""
    other, campaign = store(lc.OPTIMIZED), store(lc.OPTIMIZED)
    resp = TEST_CLIENT.put(path(campaign), json=MORE_DOSES)
    assert resp.status_code == OK
    edited = {**campaign, **MORE_DOSES, cmqry.STATUS: lc.DRAFT}
    assert resp.get_json() == edited
    assert in_database() == {other[cmqry.ID]: other,
                             campaign[cmqry.ID]: edited}


@pytest.mark.parametrize('status', lc.STATE_TABLE)
def test_delete_a_campaign(status):
    other, campaign = store(status), store(status)
    resp = TEST_CLIENT.delete(path(campaign))
    assert resp.status_code == NO_CONTENT
    assert not resp.data
    assert in_database() == {other[cmqry.ID]: other}


@pytest.mark.parametrize('campaign_id', [NOT_AN_ID, str(ObjectId())])
def test_an_id_with_no_campaign(campaign_id):
    """A malformed id, and a well-formed one no campaign has."""
    stored = store()
    missing = path({cmqry.ID: campaign_id})
    for resp in (TEST_CLIENT.get(missing),
                 TEST_CLIENT.put(missing, json=MORE_DOSES),
                 TEST_CLIENT.delete(missing)):
        assert resp.status_code == NOT_FOUND
        assert resp.get_json() == {MESSAGE: ep.NO_CAMPAIGN}
    assert in_database() == {stored[cmqry.ID]: stored}


@pytest.mark.parametrize('change', [
    INVALID, {cmqry.STATUS: lc.APPROVED}, {cmqry.ID: NOT_AN_ID}], ids=str)
def test_an_invalid_campaign(change):
    """Also one that sets what only the server does."""
    campaign = store()
    resp = TEST_CLIENT.post(ep.CAMPAIGNS_EP, json={**NEW, **change})
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {
        MESSAGE: reason(ValueError, cmqry.add_campaign, {**NEW, **change})}
    resp = TEST_CLIENT.put(path(campaign), json=change)
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {
        MESSAGE: reason(ValueError, cmqry.update_campaign, campaign, change)}
    assert in_database() == {campaign[cmqry.ID]: campaign}


@pytest.mark.parametrize('body, status, message', [
    ('[]', BAD_REQUEST, shared.NOT_AN_OBJECT),
    ('{"radius_km": NaN}', BAD_REQUEST, shared.NOT_JSON),
    ('x' * (shared.MAX_BODY_BYTES + 1), REQUEST_ENTITY_TOO_LARGE,
     shared.TOO_BIG),
], ids=['a list', 'NaN', 'too big'])
def test_a_body_that_cannot_be_used(body, status, message):
    campaign = store()
    for send, url in ((TEST_CLIENT.post, ep.CAMPAIGNS_EP),
                      (TEST_CLIENT.put, path(campaign))):
        resp = send(url, data=body, content_type='application/json')
        assert resp.status_code == status
        assert resp.get_json() == {MESSAGE: message}
    assert in_database() == {campaign[cmqry.ID]: campaign}


@pytest.mark.parametrize('status', [lc.DEPLOYED, lc.ARCHIVED])
def test_a_campaign_that_cannot_be_edited(status):
    campaign = store(status)
    resp = TEST_CLIENT.put(path(campaign), json=MORE_DOSES)
    assert resp.status_code == CONFLICT
    assert resp.get_json() == {MESSAGE: reason(
        lc.ConflictError, cmqry.update_campaign, campaign, MORE_DOSES)}
    assert in_database() == {campaign[cmqry.ID]: campaign}


def test_someone_else_saves_first(monkeypatch):
    """Their edit lands after this one reads the campaign, and is kept."""
    campaign = store()
    theirs = {cmqry.MAX_SITES: NEW[cmqry.MAX_SITES] + 1}
    read = cmqry.get_campaign

    def read_before_their_edit(campaign_id):
        as_read = read(campaign_id)
        dbc.update(cmqry.CAMPAIGNS_COLLECTION, dbc.id_filter(campaign_id),
                   theirs, db=dbc.TEST_DB)
        return as_read
    monkeypatch.setattr(cmqry, 'get_campaign', read_before_their_edit)
    resp = TEST_CLIENT.put(path(campaign), json=MORE_DOSES)
    assert resp.status_code == CONFLICT
    assert resp.get_json() == {MESSAGE: cmqry.CHANGED}
    assert in_database() == {campaign[cmqry.ID]: {**campaign, **theirs}}


def test_swagger_describes_a_campaign():
    resp = TEST_CLIENT.get(SWAGGER_EP)
    assert resp.status_code == OK
    models = resp.get_json()['definitions']
    given = models[ep.new_campaign_model.name]
    assert set(given['properties']) == set(cmqry.FIELDS)
    assert set(given['required']) == set(cmqry.FIELDS)
    shown = models[ep.campaign_model.name]
    assert set(shown['properties']) == {*cmqry.FIELDS, cmqry.ID, cmqry.STATUS}
