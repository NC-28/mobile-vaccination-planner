"""
Tests for the mobile unit endpoints, on the real query code and MongoDB.
What is stored is read directly from the database. mobile_units/tests checks
every rule; these check what the API answers.
"""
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

import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import mobile_units.query as muqry
import server.mobile_unit_endpoints as ep
import server.shared as shared
from data.checks import DAYS, END, START
from geo.points import make_point
from security.security import OWNER
from server.endpoints import app
from server.site_endpoints import hours_model, point_model

TEST_CLIENT = app.test_client()
ME = 'planner'

MESSAGE = 'message'  # where flask-restx puts the reason for an error
SWAGGER_EP = '/swagger.json'
NOT_AN_ID = 'not-an-id'
NEW = {
    muqry.NAME: 'Van 1',
    muqry.DOSE_CAPACITY: 500,
    muqry.ACTIVE: True,
    muqry.OPERATING_WINDOW: {DAYS: ['Mon', 'Tue'], START: '09:00',
                             END: '17:00'},
    muqry.BASE_LOCATION: make_point(42.0965, -75.9121),  # Binghamton
}
BROKEN_DOWN = {muqry.ACTIVE: False}
INVALID = {muqry.DOSE_CAPACITY: 0}


@pytest.fixture(scope='module', autouse=True)
def loaded_counties():
    """The real counties in the test database, dropped after."""
    counties_load.load_counties(db=dbc.TEST_DB)
    yield
    dbc.drop(counties_qry.COUNTIES_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture(autouse=True)
def no_units(logged_in):
    """Start with no mobile units, and drop any the test stores."""
    dbc.drop(muqry.UNITS_COLLECTION, db=dbc.TEST_DB)
    yield
    dbc.drop(muqry.UNITS_COLLECTION, db=dbc.TEST_DB)


def in_database():
    """Every stored unit as the API should show it, keyed by id."""
    units = {}
    for doc in dbc.read(muqry.UNITS_COLLECTION, db=dbc.TEST_DB, no_id=False):
        unit_id = doc.pop(dbc.MONGO_ID)
        units[unit_id] = {**doc, muqry.ID: unit_id}
    return units


def store(**changes):
    """Store a unit without using the API."""
    doc = {**NEW, OWNER: ME, **changes}
    unit_id = dbc.create(muqry.UNITS_COLLECTION, dict(doc),
                         db=dbc.TEST_DB).inserted_id
    return {**doc, muqry.ID: str(unit_id)}


def path(unit):
    return f'{ep.UNITS_EP}/{unit[muqry.ID]}'


def reason(function, *args):
    """Why a query function refuses these arguments."""
    with pytest.raises(ValueError) as error:
        function(*args, db=dbc.TEST_DB)
    return str(error.value)


def test_list_units():
    resp = TEST_CLIENT.get(ep.UNITS_EP)
    assert resp.status_code == OK
    assert resp.get_json() == {ep.UNITS_RESP: []}
    stored = [store(), store(**BROKEN_DOWN)]
    assert TEST_CLIENT.get(ep.UNITS_EP).get_json() == {ep.UNITS_RESP: stored}


def test_get_a_unit():
    store()
    unit = store(**BROKEN_DOWN)
    resp = TEST_CLIENT.get(path(unit))
    assert resp.status_code == OK
    assert resp.get_json() == unit


def test_add_a_unit():
    resp = TEST_CLIENT.post(ep.UNITS_EP, json=NEW)
    assert resp.status_code == CREATED
    added = resp.get_json()
    assert added == {**NEW, OWNER: ME, muqry.ID: added[muqry.ID]}
    assert in_database() == {added[muqry.ID]: added}


def test_update_changes_only_the_fields_sent():
    other, unit = store(), store()
    resp = TEST_CLIENT.put(path(unit), json=BROKEN_DOWN)
    assert resp.status_code == OK
    updated = {**unit, **BROKEN_DOWN}
    assert resp.get_json() == updated
    assert in_database() == {other[muqry.ID]: other, unit[muqry.ID]: updated}


def test_delete_a_unit():
    kept, deleted = store(), store()
    resp = TEST_CLIENT.delete(path(deleted))
    assert resp.status_code == NO_CONTENT
    assert not resp.data
    assert in_database() == {kept[muqry.ID]: kept}


@pytest.mark.parametrize('unit_id', [NOT_AN_ID, str(ObjectId())])
def test_an_id_with_no_unit(unit_id):
    """A malformed id, and a well-formed one no unit has."""
    stored = store()
    url = path({muqry.ID: unit_id})
    for resp in (TEST_CLIENT.get(url), TEST_CLIENT.put(url, json=NEW),
                 TEST_CLIENT.delete(url)):
        assert resp.status_code == NOT_FOUND
        assert resp.get_json() == {MESSAGE: ep.NO_UNIT}
    assert in_database() == {stored[muqry.ID]: stored}


def test_an_invalid_unit_is_not_stored():
    """Neither as a new one nor as a change. The answer says why."""
    unit = store()
    bad_unit = {**NEW, **INVALID}
    resp = TEST_CLIENT.post(ep.UNITS_EP, json=bad_unit)
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {MESSAGE: reason(muqry.add_unit, bad_unit)}
    resp = TEST_CLIENT.put(path(unit), json=INVALID)
    assert resp.status_code == BAD_REQUEST
    assert resp.get_json() == {
        MESSAGE: reason(muqry.update_unit, unit[muqry.ID], INVALID)}
    assert in_database() == {unit[muqry.ID]: unit}


@pytest.mark.parametrize('body, status, message', [
    ('[]', BAD_REQUEST, shared.NOT_AN_OBJECT),
    ('{"dose_capacity": NaN}', BAD_REQUEST, shared.NOT_JSON),
    ('x' * (shared.MAX_BODY_BYTES + 1), REQUEST_ENTITY_TOO_LARGE,
     shared.TOO_BIG),
], ids=['a list', 'NaN', 'too big'])
def test_a_body_that_cannot_be_used(body, status, message):
    unit = store()
    for send, url in ((TEST_CLIENT.post, ep.UNITS_EP),
                      (TEST_CLIENT.put, path(unit))):
        resp = send(url, data=body, content_type='application/json')
        assert resp.status_code == status
        assert resp.get_json() == {MESSAGE: message}
    assert in_database() == {unit[muqry.ID]: unit}


def test_swagger_describes_a_unit():
    """The fields it takes, with what its hours and base are made of."""
    models = TEST_CLIENT.get(SWAGGER_EP).get_json()['definitions']
    given = models[ep.new_unit_model.name]
    assert set(given['properties']) == set(muqry.FIELDS)
    assert set(given['required']) == set(muqry.FIELDS)
    shown = models[ep.unit_model.name]
    assert set(shown['properties']) == {*muqry.FIELDS, muqry.ID, OWNER}
    for field, model in ((muqry.OPERATING_WINDOW, hours_model),
                         (muqry.BASE_LOCATION, point_model)):
        assert model.name in str(given['properties'][field])
        assert set(models[model.name]['properties']) == set(NEW[field])
        assert set(models[model.name]['required']) == set(NEW[field])
