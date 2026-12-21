import functools

import pytest

import areas.load as areas_load
import data.db_connect as dbc
import security.accounts as accounts
import server.shared as shared


@pytest.fixture(scope='session')
def read_raw():
    """
    Gives the sites a loader reads from its raw files in the states of
    TEST_STATES, read only once: the candidate site files take several
    seconds. Copy a site to change it.
    """
    return functools.cache(
        lambda read_sites: read_sites(codes=areas_load.TEST_STATES)[0])


@pytest.fixture
def endpoints_use_test_db(monkeypatch):
    """
    Send everything an endpoint does to the test database, whichever query
    functions it calls, so no test can touch the real one.
    """
    test_db = dbc.connect_db()[dbc.TEST_DB]
    monkeypatch.setattr(dbc, 'client', {dbc.SE_DB: test_db,
                                        dbc.TEST_DB: test_db})


@pytest.fixture
def log_in(endpoints_use_test_db):
    """
    A function that logs someone in, and returns the headers they send. It
    stores their account without a password, since working out a hash takes
    long. Drops the accounts afterwards.
    """
    def headers(username):
        account = {dbc.MONGO_ID: username,
                   accounts.PASSWORD_HASH: f'not a hash of {username}'}
        if not dbc.read_one(accounts.ACCOUNTS_COLLECTION, account,
                            db=dbc.TEST_DB):
            dbc.create(accounts.ACCOUNTS_COLLECTION, dict(account),
                       db=dbc.TEST_DB)
        login = accounts.make_login(account, db=dbc.TEST_DB)
        return {shared.AUTHORIZATION: f'{shared.BEARER} {login}'}
    yield headers
    for collection in (accounts.ACCOUNTS_COLLECTION,
                       accounts.SECRETS_COLLECTION):
        dbc.drop(collection, db=dbc.TEST_DB)


@pytest.fixture
def logged_in(request, log_in, monkeypatch):
    """Every request of a test file's TEST_CLIENT is from its ME."""
    login = log_in(request.module.ME)[shared.AUTHORIZATION]
    monkeypatch.setitem(request.module.TEST_CLIENT.environ_base,
                        'HTTP_AUTHORIZATION', login)
