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
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import examples.form_filler as ff
import mobile_units.query as muqry
import server.campaign_endpoints as ep
import server.shared as shared
from security.security import OWNER
from server.endpoints import app

TEST_CLIENT = app.test_client()
ME = 'planner'

MESSAGE = 'message'  # where flask-restx puts the reason for an error
SWAGGER_EP = '/swagger.json'
NOT_AN_ID = 'not-an-id'
RESULTS = str(ObjectId())  # the id of a deployment
UNIT, OTHER_UNIT, BROKEN_UNIT = (str(ObjectId()) for _ in range(3))
NEW = {
    cmqry.NAME: 'Broome flu clinics',
    cmqry.COUNTY_FIPS: '36007',
    cmqry.AVAILABLE_DOSES: 1000,
    cmqry.UNIT_IDS: [UNIT, OTHER_UNIT],
    cmqry.FIRST_DAY: '2027-01-11',
    cmqry.LAST_DAY: '2027-01-12',
    cmqry.RADIUS_KM: 2.5,
    cmqry.OBJECTIVE: cmqry.MAX_COVERAGE,
}
MORE_DOSES = {cmqry.AVAILABLE_DOSES: 2000}
LONGER = {cmqry.LAST_DAY: '2027-01-15'}
INVALID = {cmqry.AVAILABLE_DOSES: -1}
AS_DRAFT = {cmqry.STATUS: lc.DRAFT, cmqry.DEPLOYMENT_ID: None}  # no results


@pytest.fixture(scope='module', autouse=True)
def loaded_places():
    """The real counties and areas in the test database, dropped after."""
    counties_load.load_counties(db=dbc.TEST_DB)
    areas_load.load_areas(db=dbc.TEST_DB)
    yield
    dbc.drop(counties_qry.COUNTIES_COLLECTION, db=dbc.TEST_DB)
    dbc.drop(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture(autouse=True)
def no_campaigns(logged_in):
    """
    Start with no campaigns, and with the mobile units they can use. Drop
    them, and any campaigns the test stores.
    """
    dbc.drop(cmqry.CAMPAIGNS_COLLECTION, db=dbc.TEST_DB)
    dbc.drop(muqry.UNITS_COLLECTION, db=dbc.TEST_DB)
    for unit_id in (UNIT, OTHER_UNIT, BROKEN_UNIT):
        dbc.create(muqry.UNITS_COLLECTION, {
            dbc.MONGO_ID: ObjectId(unit_id), muqry.NAME: 'Van',
            muqry.ACTIVE: unit_id != BROKEN_UNIT, OWNER: ME}, db=dbc.TEST_DB)
    yield
    dbc.drop(cmqry.CAMPAIGNS_COLLECTION, db=dbc.TEST_DB)
    dbc.drop(muqry.UNITS_COLLECTION, db=dbc.TEST_DB)


def in_database():
    """Every stored campaign with its id, keyed by it."""
    campaigns = {}
    for doc in dbc.read(cmqry.CAMPAIGNS_COLLECTION, db=dbc.TEST_DB,
                        no_id=False):
        campaign_id = doc.pop(dbc.MONGO_ID)
        campaigns[campaign_id] = {**doc, cmqry.ID: campaign_id}
    return campaigns


def store(status=lc.DRAFT):
    """Store a campaign without using the API."""
    doc = {**NEW, OWNER: ME, cmqry.STATUS: status,
           cmqry.DEPLOYMENT_ID: None if status == lc.DRAFT else RESULTS}
    campaign_id = dbc.create(cmqry.CAMPAIGNS_COLLECTION, dict(doc),
                             db=dbc.TEST_DB).inserted_id
    return {**doc, cmqry.ID: str(campaign_id)}


def as_shown(campaign):
    """A campaign as the API should show it: with what it allows now."""
    return {**campaign,
            ep.ACTIONS: [
                action for action in ep.ALL_ACTIONS
                if action in lc.STATE_TABLE.get(campaign[cmqry.STATUS], {})],
            ep.VERSION: ep.version_of(campaign)}


def path(campaign, action=None, version=None):
    url = f'{ep.CAMPAIGNS_EP}/{campaign[cmqry.ID]}'
    if action:
        url += f'/{action}'
    return url if version is None else f'{url}?{ep.VERSION}={version}'


def version_shown(campaign):
    return TEST_CLIENT.get(path(campaign)).get_json()[ep.VERSION]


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
    assert resp.get_json() == {
        ep.CAMPAIGNS_RESP: [as_shown(campaign) for campaign in stored]}


def test_one_bad_status_does_not_hide_the_other_campaigns():
    """The API never stores one, but someone could by hand."""
    good, bad = store(), store('draft')
    resp = TEST_CLIENT.get(ep.CAMPAIGNS_EP)
    assert resp.status_code == OK
    assert resp.get_json() == {
        ep.CAMPAIGNS_RESP: [as_shown(good), as_shown(bad)]}
    assert as_shown(bad)[ep.ACTIONS] == []


def test_get_a_campaign():
    store()
    campaign = store(lc.APPROVED)
    resp = TEST_CLIENT.get(path(campaign))
    assert resp.status_code == OK
    assert resp.get_json() == as_shown(campaign)


def test_create_a_campaign():
    resp = TEST_CLIENT.post(ep.CAMPAIGNS_EP, json=NEW)
    assert resp.status_code == CREATED
    campaign_id = resp.get_json()[cmqry.ID]
    created = {**NEW, **AS_DRAFT, OWNER: ME, cmqry.ID: campaign_id}
    assert resp.get_json() == as_shown(created)
    assert in_database() == {campaign_id: created}


def test_edit_a_campaign():
    """Only the fields sent change, and it's a draft with no results again."""
    other, campaign = store(lc.OPTIMIZED), store(lc.OPTIMIZED)
    resp = TEST_CLIENT.put(path(campaign), json=MORE_DOSES)
    assert resp.status_code == OK
    edited = {**campaign, **MORE_DOSES, **AS_DRAFT}
    assert resp.get_json() == as_shown(edited)
    assert in_database() == {other[cmqry.ID]: other,
                             campaign[cmqry.ID]: edited}


@pytest.mark.parametrize('action', ep.PUBLIC_ACTIONS)
@pytest.mark.parametrize('status', lc.STATE_TABLE)
def test_every_action_in_every_state(status, action):
    """
    Each is saved or refused, as the campaign says beforehand.
    campaigns/tests compares the state table with ARCHITECTURE.md.
    """
    other, campaign = store(status), store(status)
    listed = TEST_CLIENT.get(path(campaign)).get_json()[ep.ACTIONS]
    resp = TEST_CLIENT.post(path(campaign, action))
    if action in lc.STATE_TABLE[status]:
        assert action in listed
        assert resp.status_code == OK
        campaign[cmqry.STATUS] = lc.STATE_TABLE[status][action]
        if campaign[cmqry.STATUS] == lc.DRAFT:
            campaign.update(AS_DRAFT)
        assert resp.get_json() == as_shown(campaign)
    else:
        assert action not in listed
        assert resp.status_code == CONFLICT
        assert resp.get_json() == {MESSAGE: reason(
            lc.ConflictError, cmqry.apply_action, campaign, action)}
    assert in_database() == {other[cmqry.ID]: other,
                             campaign[cmqry.ID]: campaign}


def test_every_action_there_is():
    """Optimizing has its own endpoint, which test_deployments.py tests."""
    assert set(ep.ALL_ACTIONS) == {
        action for row in lc.STATE_TABLE.values() for action in row}
    assert set(ep.PUBLIC_ACTIONS) == set(ep.ALL_ACTIONS) - {lc.OPTIMIZE}


def test_not_an_action():
    campaign = store()
    resp = TEST_CLIENT.post(path(campaign, 'explode'))
    assert resp.status_code == NOT_FOUND
    assert resp.get_json() == {MESSAGE: ep.NO_ACTION}
    assert in_database() == {campaign[cmqry.ID]: campaign}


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
                 TEST_CLIENT.delete(missing),
                 *(TEST_CLIENT.post(path({cmqry.ID: campaign_id}, action))
                   for action in ep.PUBLIC_ACTIONS)):
        assert resp.status_code == NOT_FOUND
        assert resp.get_json() == {MESSAGE: ep.NO_CAMPAIGN}
    assert in_database() == {stored[cmqry.ID]: stored}


@pytest.mark.parametrize('change', [
    INVALID, {cmqry.UNIT_IDS: [UNIT, BROKEN_UNIT]},
    {cmqry.STATUS: lc.APPROVED}, {cmqry.DEPLOYMENT_ID: RESULTS},
    {cmqry.ID: NOT_AN_ID}, {ep.ACTIONS: []}], ids=str)
def test_an_invalid_campaign(change):
    """Also one that sets what only the server does."""
    campaign = store()
    resp = TEST_CLIENT.post(ep.CAMPAIGNS_EP, json={**NEW, **change})
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {
        MESSAGE: reason(ValueError, cmqry.add_campaign, {**NEW, **change},
                        ME)}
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


@pytest.mark.parametrize('send', [
    lambda campaign: TEST_CLIENT.put(path(campaign), json=MORE_DOSES),
    lambda campaign: TEST_CLIENT.post(path(campaign, lc.ARCHIVE)),
], ids=['edit', 'action'])
def test_someone_else_saves_first(monkeypatch, send):
    """Their edit lands after this one reads the campaign, and is kept."""
    campaign = store()
    theirs = LONGER
    read = cmqry.get_campaign

    def read_before_their_edit(campaign_id):
        as_read = read(campaign_id)
        dbc.update(cmqry.CAMPAIGNS_COLLECTION, dbc.id_filter(campaign_id),
                   theirs, db=dbc.TEST_DB)
        return as_read
    monkeypatch.setattr(cmqry, 'get_campaign', read_before_their_edit)
    resp = send(campaign)
    assert resp.status_code == CONFLICT
    assert resp.get_json() == {MESSAGE: cmqry.CHANGED}
    assert in_database() == {campaign[cmqry.ID]: {**campaign, **theirs}}


def test_the_version_says_if_anything_changed():
    """
    Each change gives a new one, whichever field it's in. Undoing it gives
    the old one back, since the campaign is what the person was shown again.
    """
    campaign = store(lc.OPTIMIZED)
    seen = [version_shown(campaign)]
    changes = [{**MORE_DOSES}, {cmqry.NAME: 'Renamed'},
               {cmqry.COUNTY_FIPS: '36107'}, {cmqry.UNIT_IDS: [UNIT]},
               {cmqry.FIRST_DAY: '2027-01-12'}, LONGER, {cmqry.RADIUS_KM: 9},
               {cmqry.OBJECTIVE: 'other'}, {cmqry.STATUS: lc.APPROVED},
               {cmqry.DEPLOYMENT_ID: str(ObjectId())}]
    assert {field for change in changes for field in change} == (
        set(campaign) - {cmqry.ID, OWNER})  # which never changes
    for change in changes:
        for fields in (change, campaign):
            dbc.update(cmqry.CAMPAIGNS_COLLECTION,
                       dbc.id_filter(campaign[cmqry.ID]),
                       {field: fields[field] for field in change},
                       db=dbc.TEST_DB)
            seen.append(version_shown(campaign))
    assert seen[::2] == [seen[0]] * (len(changes) + 1)
    assert len({seen[0], *seen[1::2]}) == len(changes) + 1


@pytest.mark.parametrize('status, action, send', [
    (lc.DRAFT, None, {'method': 'PUT', 'json': MORE_DOSES}),
    (lc.DRAFT, None, {'method': 'DELETE'}),
    *((next(status for status in lc.STATE_TABLE
            if action in lc.STATE_TABLE[status]), action, {'method': 'POST'})
      for action in ep.ALL_ACTIONS)], ids=lambda value: str(value))
def test_a_campaign_changed_since_it_was_shown(status, action, send):
    """
    An edit, action or delete with the version from before a colleague's
    change, or with a blank one, is refused, and theirs is kept.
    """
    campaign = store(status)
    older = version_shown(campaign)
    theirs = LONGER
    dbc.update(cmqry.CAMPAIGNS_COLLECTION, dbc.id_filter(campaign[cmqry.ID]),
               theirs, db=dbc.TEST_DB)
    for version in (older, ''):
        resp = TEST_CLIENT.open(path(campaign, action, version), **send)
        assert resp.status_code == CONFLICT
        assert resp.get_json() == {MESSAGE: cmqry.CHANGED}
        assert in_database() == {campaign[cmqry.ID]: {**campaign, **theirs}}


def test_each_answer_has_the_version_for_the_next_change():
    """So a page can make several changes without reading it again."""
    shown = TEST_CLIENT.post(ep.CAMPAIGNS_EP, json=NEW).get_json()
    for action, send in ((None, {'method': 'PUT', 'json': MORE_DOSES}),
                         (None, {'method': 'PUT', 'json': {}}),
                         (lc.ARCHIVE, {'method': 'POST'})):
        resp = TEST_CLIENT.open(path(shown, action, shown[ep.VERSION]),
                                **send)
        assert resp.status_code == OK
        shown = resp.get_json()
        assert shown[ep.VERSION] == version_shown(shown)
    assert shown[cmqry.STATUS] == lc.ARCHIVED
    resp = TEST_CLIENT.delete(path(shown, version=shown[ep.VERSION]))
    assert resp.status_code == NO_CONTENT
    assert in_database() == {}


def test_a_campaign_filled_in_from_the_form():
    """
    Which has no units to choose from, and no dates. campaigns/tests checks
    that what it says is true.
    """
    resp = TEST_CLIENT.get(ep.FORM_EP)
    assert resp.status_code == OK
    fields = resp.get_json()[ep.FORM_RESP]
    filled = {}
    for field in fields:
        assert set(field) <= set(ep.form_field_model)
        choices = [*field.get(ff.CHOICES, {}), field.get(ff.LOW_VAL),
                   field[ff.QSTN]]
        first = next(value for value in choices if value is not None)
        filled[field[ff.FLD_NM]] = field.get(ff.DEFAULT, first)
    filled.update({field: NEW[field] for field in (
        cmqry.UNIT_IDS, cmqry.FIRST_DAY, cmqry.LAST_DAY)})
    resp = TEST_CLIENT.post(ep.CAMPAIGNS_EP, json=filled)
    assert resp.status_code == CREATED
    campaign_id = resp.get_json()[cmqry.ID]
    assert in_database() == {campaign_id: {
        **filled, cmqry.OBJECTIVE: cmqry.MAX_COVERAGE, **AS_DRAFT,
        OWNER: ME, cmqry.ID: campaign_id}}


def test_swagger_describes_a_campaign():
    resp = TEST_CLIENT.get(SWAGGER_EP)
    assert resp.status_code == OK
    spec = resp.get_json()
    models = spec['definitions']
    given = models[ep.new_campaign_model.name]
    assert set(given['properties']) == set(cmqry.FIELDS)
    assert set(given['required']) == set(cmqry.FIELDS) - {cmqry.OBJECTIVE}
    shown = models[ep.campaign_model.name]
    assert set(shown['properties']) == {*cmqry.FIELDS, cmqry.ID, cmqry.STATUS,
                                        cmqry.DEPLOYMENT_ID, ep.ACTIONS,
                                        ep.VERSION, OWNER}
    action = spec['paths']['/campaigns/{campaign_id}/{action}']['parameters']
    assert list(ep.PUBLIC_ACTIONS) in [param.get('enum') for param in action]
