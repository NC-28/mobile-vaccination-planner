import pytest

import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import mobile_units.query as qry


@pytest.fixture(scope='module')
def loaded_counties():
    """Load the counties into the test database, and drop them afterwards."""
    counties_load.load_counties(db=dbc.TEST_DB)
    yield
    dbc.drop(counties_qry.COUNTIES_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture
def no_units(loaded_counties):
    """Start with no mobile units, and drop any the test stores."""
    dbc.drop(qry.UNITS_COLLECTION, db=dbc.TEST_DB)
    yield
    dbc.drop(qry.UNITS_COLLECTION, db=dbc.TEST_DB)
