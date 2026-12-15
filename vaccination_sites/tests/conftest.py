import pytest

import areas.load as areas_load
import areas.query as areas_qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import vaccination_sites.load as load
import vaccination_sites.query as qry


@pytest.fixture(scope='session')
def raw_sites():
    """The sites in the raw file, read only once as that takes seconds."""
    return load.read_sites()[0]


@pytest.fixture
def loaded_sites(raw_sites):
    """Load the sites into the test database, and drop them afterwards."""
    dbc.drop(qry.SITES_COLLECTION, db=dbc.TEST_DB)
    dbc.create_many(qry.SITES_COLLECTION, [dict(site) for site in raw_sites],
                    db=dbc.TEST_DB)
    dbc.create_geo_index(qry.SITES_COLLECTION, db=dbc.TEST_DB)
    yield
    dbc.drop(qry.SITES_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture
def indexed_areas():
    """Areas loaded (so indexed) into the test database, dropped after."""
    areas_load.load_areas(db=dbc.TEST_DB)
    yield
    dbc.drop(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture
def indexed_counties():
    """Counties loaded (so indexed) into the test database, dropped after."""
    counties_load.load_counties(db=dbc.TEST_DB)
    yield
    dbc.drop(counties_qry.COUNTIES_COLLECTION, db=dbc.TEST_DB)
