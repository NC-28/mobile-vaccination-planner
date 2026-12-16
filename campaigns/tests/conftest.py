import pytest
from bson import ObjectId

import areas.load as areas_load
import areas.query as areas_qry
import campaigns.query as qry
import data.db_connect as dbc
import deployments.query as deployments_qry
import mobile_units.query as units_qry
from security.security import OWNER


@pytest.fixture(scope='module')
def loaded_areas():
    """Load the areas into the test database, and drop them afterwards."""
    areas_load.load_areas(db=dbc.TEST_DB)
    yield
    dbc.drop(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture
def no_campaigns(loaded_areas):
    """Start with no campaigns, deployments or units, and drop any stored."""
    collections = (qry.CAMPAIGNS_COLLECTION,
                   deployments_qry.DEPLOYMENTS_COLLECTION,
                   units_qry.UNITS_COLLECTION)
    for collection in collections:
        dbc.drop(collection, db=dbc.TEST_DB)
    yield
    for collection in collections:
        dbc.drop(collection, db=dbc.TEST_DB)


@pytest.fixture
def store_unit(no_campaigns):
    """A function that stores a mobile unit, as far as campaigns use it."""
    def store(unit_id, name, active=True, owner=None):
        dbc.create(units_qry.UNITS_COLLECTION, {
            dbc.MONGO_ID: ObjectId(unit_id), units_qry.NAME: name,
            units_qry.ACTIVE: active, OWNER: owner}, db=dbc.TEST_DB)
    return store
