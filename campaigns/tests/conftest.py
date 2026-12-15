import pytest

import areas.load as areas_load
import areas.query as areas_qry
import campaigns.query as qry
import data.db_connect as dbc
import deployments.query as deployments_qry


@pytest.fixture(scope='module')
def loaded_areas():
    """Load the areas into the test database, and drop them afterwards."""
    areas_load.load_areas(db=dbc.TEST_DB)
    yield
    dbc.drop(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture
def no_campaigns(loaded_areas):
    """Start with no campaigns or deployments, and drop any stored."""
    collections = (qry.CAMPAIGNS_COLLECTION,
                   deployments_qry.DEPLOYMENTS_COLLECTION)
    for collection in collections:
        dbc.drop(collection, db=dbc.TEST_DB)
    yield
    for collection in collections:
        dbc.drop(collection, db=dbc.TEST_DB)
