import functools

import pytest

import data.db_connect as dbc


@pytest.fixture(scope='session')
def read_raw():
    """
    Gives the sites a loader reads from its raw files, read only once: the
    candidate site files take several seconds. Copy a site to change it.
    """
    return functools.cache(lambda read_sites: read_sites()[0])


@pytest.fixture
def endpoints_use_test_db(monkeypatch):
    """
    Send everything an endpoint does to the test database, whichever query
    functions it calls, so no test can touch the real one.
    """
    test_db = dbc.connect_db()[dbc.TEST_DB]
    monkeypatch.setattr(dbc, 'client', {dbc.SE_DB: test_db,
                                        dbc.TEST_DB: test_db})
