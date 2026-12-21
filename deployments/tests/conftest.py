import pytest
from bson import ObjectId

import areas.load as areas_load
import areas.query as areas_qry
import campaigns.query as campaigns_qry
import candidate_sites.load as candidates_load
import candidate_sites.query as candidates_qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import deployments.query as qry
import mobile_units.query as units_qry
import vaccination_sites.load as sites_load
import vaccination_sites.query as sites_qry
from data.checks import DAYS, END, START, WEEK
from geo.points import make_point

BINGHAMTON = make_point(42.0965, -75.9121)
WEEKDAYS = {DAYS: list(WEEK[:5]), START: '09:00', END: '17:00'}


@pytest.fixture
def no_deployments():
    """Start with no deployments, and drop any the test stores."""
    dbc.drop(qry.DEPLOYMENTS_COLLECTION, db=dbc.TEST_DB)
    yield
    dbc.drop(qry.DEPLOYMENTS_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture
def no_campaigns(loaded_places, no_deployments):
    """The same for campaigns, with every county and site to plan with."""
    dbc.drop(campaigns_qry.CAMPAIGNS_COLLECTION, db=dbc.TEST_DB)
    yield
    dbc.drop(campaigns_qry.CAMPAIGNS_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture
def store_unit():
    """
    A function that stores a mobile unit directly, and returns its id. It
    carries 500 doses and works Monday to Friday, unless it's told otherwise.
    There are none to start with, and the stored ones are dropped.
    """
    def store(unit_id=None, **changes):
        unit = {dbc.MONGO_ID: ObjectId(unit_id), units_qry.NAME: 'Van',
                units_qry.DOSE_CAPACITY: 500, units_qry.ACTIVE: True,
                units_qry.OPERATING_WINDOW: WEEKDAYS,
                units_qry.BASE_LOCATION: BINGHAMTON, **changes}
        return str(dbc.create(units_qry.UNITS_COLLECTION, unit,
                              db=dbc.TEST_DB).inserted_id)
    dbc.drop(units_qry.UNITS_COLLECTION, db=dbc.TEST_DB)
    yield store
    dbc.drop(units_qry.UNITS_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture(scope='module')
def loaded_places():
    """The real counties, areas and sites, dropped afterwards."""
    counties_load.load_counties(db=dbc.TEST_DB)
    areas_load.load_areas(db=dbc.TEST_DB)
    sites_load.load_sites(db=dbc.TEST_DB, codes=areas_load.TEST_STATES)
    candidates_load.load_candidates(db=dbc.TEST_DB,
                                    codes=areas_load.TEST_STATES)
    yield
    for collection in (counties_qry.COUNTIES_COLLECTION,
                       areas_qry.AREAS_COLLECTION, sites_qry.SITES_COLLECTION,
                       candidates_qry.CANDIDATES_COLLECTION):
        dbc.drop(collection, db=dbc.TEST_DB)
