import pytest

import candidate_sites.load as candidates_load
import candidate_sites.query as candidates_qry
import data.db_connect as dbc


@pytest.fixture(scope='module')
def loaded_candidates():
    """Load the candidates into the test database, and drop them afterwards."""
    candidates_load.load_candidates(db=dbc.TEST_DB)
    yield
    dbc.drop(candidates_qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)
