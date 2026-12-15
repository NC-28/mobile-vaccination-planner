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

# tests Campaign for required fields 
def test_campaign_model_fields():
    expected = {
        'available_doses', 'mobile_units', 'max_sites',
        'radius', 'objective'
    }
    assert set(ep.campaign_model.keys()) == expected

def test_campaign_fields_required():
    for field in ep.campaign_model.values():
        assert field.required is True

def test_campaign_field_types():
    assert isinstance(ep.campaign_model['available_doses'], fields.Integer)
    assert isinstance(ep.campaign_model['radius'], fields.Float)
    assert isinstance(ep.campaign_model['objective'], fields.String)

def test_mobile_unit_model_fields():
    expected = {'name', 'dose_capacity', 'active', 'operating_window'}
    assert set(ep.mobile_unit_model.keys()) == expected

@pytest.mark.skip(reason='Endpoint for campaign creation not implemented')
def test_create_campaign():
    payload = {'available_doses': 100, 'mobile_units': 5, 'max_sites': 5,
               'radius': 100.0, 'objective': 'coverage'}
    response = TEST_CLIENT.post('/campaigns', json=payload)
    assert response.status_code == 201

def test_mobile_unit_fields_required():
    for field in ep.mobile_unit_model.values():
        assert field.required is True

def test_mobile_unit_field_types():
    assert isinstance(ep.mobile_unit_model['name'], fields.String)
    assert isinstance(ep.mobile_unit_model['dose_capacity'], fields.Integer)
    assert isinstance(ep.mobile_unit_model['active'], fields.Boolean)
    assert isinstance(ep.mobile_unit_model['operating_window'], fields.String)


@pytest.mark.parametrize("field, value, expected", [
    ("available_doses", -1, "available_doses cannot be negative"),
    ("mobile_units", -1, "mobile_units cannot be negative"),
    ("max_sites", -1, "max_sites cannot be negative"),
    ("radius", 0, "radius must be positive"),
    ("radius", -1, "radius must be positive"),
    ("radius", 10, None),
])
def test_validate_campaign(field, value, expected):
    data = {
        "available_doses": 100,
        "mobile_units": 5,
        "max_sites": 5,
        "radius": 10,
        "objective": "coverage",
    }
    data[field] = value
    assert ep.validate_campaign(data) == expected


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


@pytest.mark.parametrize("field", [
    "available_doses",
    "mobile_units",
    "max_sites",
])
def test_validate_campaign_zero_values(field):
    data = {
        "available_doses": 100,
        "mobile_units": 5,
        "max_sites": 5,
        "radius": 10,
        "objective": "coverage",
    }
    data[field] = 0
    assert ep.validate_campaign(data) is None


@patch('states.query.get_states', return_value={})
def test_states_empty(mock_get_states):
    resp = TEST_CLIENT.get(STATES_EP)
    assert resp.status_code == OK
    assert resp.get_json()[STATE_RESP] == {}
    mock_get_states.assert_called_once()
