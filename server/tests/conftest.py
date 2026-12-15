import pytest

import data.db_connect as dbc


@pytest.fixture
def endpoints_use_test_db(monkeypatch):
    """
    Send everything an endpoint does to the test database, whichever query
    functions it calls, so no test can touch the real one.
    """
    test_db = dbc.connect_db()[dbc.TEST_DB]
    monkeypatch.setattr(dbc, 'client', {dbc.SE_DB: test_db,
                                        dbc.TEST_DB: test_db})
