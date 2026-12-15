import pytest

import data.db_connect as dbc
import deployments.query as qry


@pytest.fixture
def no_deployments():
    """Start with no deployments, and drop any the test stores."""
    dbc.drop(qry.DEPLOYMENTS_COLLECTION, db=dbc.TEST_DB)
    yield
    dbc.drop(qry.DEPLOYMENTS_COLLECTION, db=dbc.TEST_DB)
