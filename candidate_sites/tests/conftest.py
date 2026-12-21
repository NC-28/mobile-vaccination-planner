import pytest

import areas.load as areas_load
import areas.query as areas_qry
import candidate_sites.load as load
import candidate_sites.query as qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc


@pytest.fixture(scope='module')
def loaded_candidates():
    """
    Load the candidates of the states that are on into the test database,
    and drop them afterwards.
    """
    load.load_candidates(db=dbc.TEST_DB, codes=areas_load.read_states_on())
    yield
    dbc.drop(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)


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
