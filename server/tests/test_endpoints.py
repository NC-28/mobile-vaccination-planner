from http.client import (
    BAD_REQUEST,
    FORBIDDEN,
    NOT_ACCEPTABLE,
    NOT_FOUND,
    OK,
    SERVICE_UNAVAILABLE,
)

from unittest.mock import patch

from flask_restx import fields

import pytest

import server.endpoints as ep
from server.area_endpoints import STATES_EP, STATE_RESP
from server.site_endpoints import SITES_EP

TEST_CLIENT = ep.app.test_client()


def test_hello():
    resp = TEST_CLIENT.get(ep.HELLO_EP)
    resp_json = resp.get_json()
    assert ep.HELLO_RESP in resp_json


def test_endpoints():
    resp = TEST_CLIENT.get(ep.ENDPOINT_EP)
    assert resp.status_code == OK
    resp_json = resp.get_json()
    assert ep.ENDPOINT_RESP in resp_json
    # the list of routes should include our own routes
    assert ep.HELLO_EP in resp_json[ep.ENDPOINT_RESP]


TEST_STATES = {'Test State': {'capital': 'Test City'}}


# fake get_states so this only tests the endpoint itself
@patch('states.query.get_states', return_value=TEST_STATES)
def test_states(mock_get_states):
    resp = TEST_CLIENT.get(STATES_EP)
    assert resp.status_code == OK
    resp_json = resp.get_json()
    assert resp_json[STATE_RESP] == TEST_STATES
    mock_get_states.assert_called_once()

def test_mobile_unit_model_fields():
    expected = {'name', 'dose_capacity', 'active', 'operating_window'}
    assert set(ep.mobile_unit_model.keys()) == expected

def test_mobile_unit_fields_required():
    for field in ep.mobile_unit_model.values():
        assert field.required is True

def test_mobile_unit_field_types():
    assert isinstance(ep.mobile_unit_model['name'], fields.String)
    assert isinstance(ep.mobile_unit_model['dose_capacity'], fields.Integer)
    assert isinstance(ep.mobile_unit_model['active'], fields.Boolean)
    assert isinstance(ep.mobile_unit_model['operating_window'], fields.String)


@pytest.mark.parametrize("field, value, expected", [
    ("name", "", "Mobile unit name is required"),
    ("dose_capacity", 0, "Dose capacity must be positive"),
    ("dose_capacity", -1, "Dose capacity must be positive"),
    ("operating_window", "", "Operating window is required"),
    ("dose_capacity", 100, None),
])
def test_validate_mobile_unit(field, value, expected):
    data = {
        "name": "Unit 1",
        "dose_capacity": 100,
        "active": True,
        "operating_window": "9 AM - 5 PM",
    }
    data[field] = value
    assert ep.validate_mobile_unit(data) == expected


def test_endpoints_complete_and_sorted():
    resp = TEST_CLIENT.get(ep.ENDPOINT_EP)
    assert resp.status_code == OK

    routes = resp.get_json()[ep.ENDPOINT_RESP]

    assert routes == sorted(routes)
    assert ep.HELLO_EP in routes
    assert ep.ENDPOINT_EP in routes
    assert STATES_EP in routes
    assert SITES_EP in routes


@patch('states.query.get_states', return_value={})
def test_states_empty(mock_get_states):
    resp = TEST_CLIENT.get(STATES_EP)
    assert resp.status_code == OK
    assert resp.get_json()[STATE_RESP] == {}
    mock_get_states.assert_called_once()
