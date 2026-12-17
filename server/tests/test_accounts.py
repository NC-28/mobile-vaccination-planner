"""
Tests for the endpoints to sign up and log in, and for how a request says who
sends it, on the real MongoDB. security/tests checks every rule; these check
what the API answers.
"""
import itertools
import json
import math
from http.client import (
    BAD_REQUEST,
    CONFLICT,
    CREATED,
    OK,
    REQUEST_ENTITY_TOO_LARGE,
    SERVICE_UNAVAILABLE,
    TOO_MANY_REQUESTS,
    UNAUTHORIZED,
)

import pytest
import werkzeug.exceptions as wz

import data.db_connect as dbc
import security.accounts as acc
import security.captcha as captcha
import server.account_endpoints as ep
import server.shared as shared
from server.endpoints import app

TEST_CLIENT = app.test_client()

MESSAGE = 'message'  # where flask-restx puts the reason for an error
NAME, PASSWORD = 'planner', 'a long password'
PROOF = 'x' * captcha.MAX_PROOF
NEW = {acc.USERNAME: NAME, acc.PASSWORD: PASSWORD, ep.CAPTCHA_TOKEN: PROOF}
LOGIN = {field: NEW[field] for field in ep.LOGIN_FIELDS}

# What could be sent in any field
ODD_VALUES = [None, True, 0, 1e308, 2 ** 70, '', ' ', '\0', 'é', '\ud83d',
              '\ud83d' * 12, 'x' * 12, 'x' * 1000, 'x' * 100_000, [], [NAME],
              {}, {'a': 1}, {'$gt': ''}, [[[]]], math.nan]


@pytest.fixture(autouse=True)
def no_accounts(endpoints_use_test_db):
    """Start with no accounts, and drop any the test stores."""
    collections = (acc.ACCOUNTS_COLLECTION, acc.SECRETS_COLLECTION)
    for collection in collections:
        dbc.drop(collection, db=dbc.TEST_DB)
    yield
    for collection in collections:
        dbc.drop(collection, db=dbc.TEST_DB)


@pytest.fixture(autouse=True)
def proofs(monkeypatch):
    """Every proof is good, without asking Cloudflare. Gives those used."""
    used = []
    monkeypatch.setattr(captcha, 'check', used.append)
    return used


def post(path, body):
    resp = TEST_CLIENT.post(path, json=body)
    return resp.status_code, resp.get_json()


def stored_names():
    return {account[dbc.MONGO_ID] for account in dbc.read(
        acc.ACCOUNTS_COLLECTION, db=dbc.TEST_DB, no_id=False)}


def who_sends(*headers):
    """Who a request with these headers is from, in the app's eyes."""
    with app.test_request_context(headers=[
            (shared.AUTHORIZATION, header) for header in headers]):
        return shared.current_account()


def test_sign_up_then_log_in(proofs):
    status, account = post(ep.SIGNUP_EP, NEW)
    assert status == CREATED
    assert set(account) == set(ep.logged_in_model) == {acc.USERNAME, acc.TOKEN}
    assert proofs == [PROOF]
    assert stored_names() == {NAME}
    status, again = post(ep.LOGIN_EP, LOGIN)
    assert status == OK
    assert set(again) == set(account)
    for answer in (account, again):
        assert answer[acc.USERNAME] == NAME
        for kind in (shared.BEARER, shared.BEARER.lower()):
            assert who_sends(f'{kind} {answer[acc.TOKEN]}') == NAME


def refuse(error):
    def check(proof):
        raise error
    return check


def test_a_sign_up_that_is_refused(monkeypatch):
    """The reason is given, and nothing is stored."""
    for body, reason in (
            ({**NEW, acc.USERNAME: 'a b'}, acc.NOT_A_USERNAME),
            ({**NEW, acc.PASSWORD: 'short'}, acc.NOT_A_PASSWORD),
            (LOGIN, f"Missing fields: ['{ep.CAPTCHA_TOKEN}']"),
            ({**NEW, 'admin': True}, "Unknown fields: ['admin']")):
        assert post(ep.SIGNUP_EP, body) == (BAD_REQUEST, {MESSAGE: reason})
    for error, status in ((ValueError('no'), BAD_REQUEST),
                          (captcha.UnavailableError('no'),
                           SERVICE_UNAVAILABLE)):
        monkeypatch.setattr(captcha, 'check', refuse(error))
        assert post(ep.SIGNUP_EP, NEW) == (status, {MESSAGE: 'no'})
    assert stored_names() == set()


@pytest.mark.parametrize('field', ep.LOGIN_FIELDS)
def test_a_login_needs_both_fields_and_no_others(field):
    post(ep.SIGNUP_EP, NEW)
    missing = {name: value for name, value in LOGIN.items() if name != field}
    assert post(ep.LOGIN_EP, missing) == (
        BAD_REQUEST, {MESSAGE: f"Missing fields: ['{field}']"})
    assert post(ep.LOGIN_EP, NEW) == (
        BAD_REQUEST, {MESSAGE: f"Unknown fields: ['{ep.CAPTCHA_TOKEN}']"})


def test_a_name_that_is_taken():
    post(ep.SIGNUP_EP, NEW)
    taken = {**NEW, acc.USERNAME: NAME.upper()}
    assert post(ep.SIGNUP_EP, taken) == (CONFLICT, {MESSAGE: acc.TAKEN})


def test_wrong_passwords():
    """Word for word the same for a name that nobody has, until it locks."""
    post(ep.SIGNUP_EP, NEW)
    wrong = {**LOGIN, acc.PASSWORD: 'a wrong password'}
    nobody = {**LOGIN, acc.USERNAME: 'nobody'}
    for _ in range(acc.MAX_WRONG):
        for body in (wrong, nobody):
            assert post(ep.LOGIN_EP, body) == (UNAUTHORIZED,
                                               {MESSAGE: acc.WRONG})
    assert post(ep.LOGIN_EP, LOGIN) == (TOO_MANY_REQUESTS,
                                        {MESSAGE: acc.LOCKED})


@pytest.mark.parametrize('path, body', [
    (ep.SIGNUP_EP, NEW), (ep.LOGIN_EP, LOGIN)])
def test_no_value_crashes_it(path, body):
    """Nor does an answer repeat a password, or say what the key is."""
    post(ep.SIGNUP_EP, {**NEW, acc.USERNAME: 'someone'})
    key = dbc.read(acc.SECRETS_COLLECTION, db=dbc.TEST_DB)[0][acc.KEY]
    for field, value in itertools.product(body, ODD_VALUES):
        status, answer = post(path, {**body, field: value})
        assert status in (CREATED, BAD_REQUEST, UNAUTHORIZED, CONFLICT,
                          TOO_MANY_REQUESTS)
        if status != CREATED:
            assert set(answer) == {MESSAGE}
        shown = json.dumps(answer)
        assert key not in shown and PASSWORD not in shown


@pytest.mark.parametrize('path', [ep.SIGNUP_EP, ep.LOGIN_EP])
def test_a_body_that_is_not_a_json_object(path):
    for data, status, reason in (
            ('{', BAD_REQUEST, shared.NOT_JSON),
            ('[]', BAD_REQUEST, shared.NOT_AN_OBJECT),
            ('x' * (shared.MAX_BODY_BYTES + 1), REQUEST_ENTITY_TOO_LARGE,
             shared.TOO_BIG)):
        resp = TEST_CLIENT.post(path, data=data,
                                content_type='application/json')
        assert (resp.status_code, resp.get_json()) == (status,
                                                       {MESSAGE: reason})


def test_a_visitor_sends_no_login():
    assert who_sends() is None


def test_a_login_that_is_not_valid():
    """Whatever is in the header, it's a 401 with the reason."""
    _, account = post(ep.SIGNUP_EP, NEW)
    login = account[acc.TOKEN]
    headers = [
        '', ' ', login, f'{shared.BEARER}{login}', f'Basic {login}',
        shared.BEARER, f'{shared.BEARER} ', f'{shared.BEARER} null',
        f'{shared.BEARER}  {login}', f'{shared.BEARER} {login[:-1]}',
        f'{shared.BEARER} {login} {login}', f'{shared.BEARER} \xff.é.\0',
        f'{shared.BEARER} {"." * 10_000}', 'Basic %%%', 'Digest a=b']
    for header in headers:
        with pytest.raises(wz.Unauthorized) as error:
            who_sends(header)
        assert error.value.data == {MESSAGE: shared.BAD_LOGIN}


def test_the_login_of_a_deleted_account():
    _, account = post(ep.SIGNUP_EP, NEW)
    header = f'{shared.BEARER} {account[acc.TOKEN]}'
    assert who_sends(header) == NAME
    dbc.drop(acc.ACCOUNTS_COLLECTION, db=dbc.TEST_DB)
    with pytest.raises(wz.Unauthorized):
        who_sends(header)
