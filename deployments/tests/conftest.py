import pytest

import areas.load as areas_load
import areas.query as areas_qry
import campaigns.query as campaigns_qry
import candidate_sites.load as candidates_load
import candidate_sites.query as candidates_qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import deployments.query as qry
import vaccination_sites.load as sites_load
import vaccination_sites.query as sites_qry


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


@pytest.fixture(scope='module')
def loaded_places():
    """The real counties, areas and sites, dropped afterwards."""
    counties_load.load_counties(db=dbc.TEST_DB)
    areas_load.load_areas(db=dbc.TEST_DB)
    sites_load.load_sites(db=dbc.TEST_DB)
    candidates_load.load_candidates(db=dbc.TEST_DB)
    yield
    for collection in (counties_qry.COUNTIES_COLLECTION,
                       areas_qry.AREAS_COLLECTION, sites_qry.SITES_COLLECTION,
                       candidates_qry.CANDIDATES_COLLECTION):
        dbc.drop(collection, db=dbc.TEST_DB)
