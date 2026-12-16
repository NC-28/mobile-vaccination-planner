"""
Tests for storing deployments, on the real MongoDB. What is stored is read
directly from the database, not through the functions being tested.
"""
import copy

import pytest
from bson import ObjectId

import data.db_connect as dbc
import deployments.query as qry
from access.optimizer import CAMPAIGN_ID, SELECTED_SITES, SITE_ID

NOT_AN_ID = 'not an id'
CAMPAIGN, OTHER_CAMPAIGN = str(ObjectId()), str(ObjectId())
# Shaped like what the optimizer returns, and some of what it's given
OPTIMIZED = {
    CAMPAIGN_ID: CAMPAIGN,
    SELECTED_SITES: [{SITE_ID: str(ObjectId()),
                      'new_area_ids': ['36007000100', '36007000200'],
                      'gain': 900, 'doses': 250}],
    'metrics': {'post_coverage_pct': 82.63, 'doses_unused': 0},
}
SETTINGS = {'radius_km': 5, 'available_doses': 250}
RESULT = {**OPTIMIZED, qry.SETTINGS: SETTINGS, qry.IS_SCENARIO: False}
SCENARIO = {**RESULT, qry.IS_SCENARIO: True}

pytestmark = pytest.mark.usefixtures('no_deployments')


def in_database():
    """Every stored deployment by id, in the form the queries return."""
    deployments = {}
    for doc in dbc.read(qry.DEPLOYMENTS_COLLECTION, db=dbc.TEST_DB,
                        no_id=False):
        deployment_id = doc.pop(dbc.MONGO_ID)
        deployments[deployment_id] = {**doc, qry.ID: deployment_id}
    return deployments


def store(deployment, **fields):
    """Store a deployment directly, and return it as it would be read."""
    doc = {**deployment, **fields}
    dbc.create(qry.DEPLOYMENTS_COLLECTION, doc, db=dbc.TEST_DB)  # adds an _id
    deployment_id = str(doc.pop(dbc.MONGO_ID))
    return {**doc, qry.ID: deployment_id}


@pytest.mark.parametrize('is_scenario', [False, True])
def test_add_a_deployment(is_scenario):
    given = copy.deepcopy((OPTIMIZED, SETTINGS))
    added = qry.add_deployment(*given, is_scenario, db=dbc.TEST_DB)
    assert given == (OPTIMIZED, SETTINGS), 'what it was given has changed'
    assert added == {**RESULT, qry.IS_SCENARIO: is_scenario,
                     qry.ID: added[qry.ID]}
    assert in_database() == {added[qry.ID]: added}
    assert qry.get_deployment(added[qry.ID], db=dbc.TEST_DB) == added


AS_TYPED = [str.lower, str.upper]  # either finds the campaign


@pytest.mark.parametrize('typed', AS_TYPED)
def test_get_scenarios(typed):
    """Only this campaign's, without its results, oldest first."""
    store(RESULT)
    store(SCENARIO, **{CAMPAIGN_ID: OTHER_CAMPAIGN})
    assert qry.get_scenarios(typed(CAMPAIGN), db=dbc.TEST_DB) == []
    oldest_first = sorted(ObjectId() for _ in range(3))
    stored = [store(SCENARIO, **{dbc.MONGO_ID: scenario_id})
              for scenario_id in reversed(oldest_first)]
    assert qry.get_scenarios(typed(CAMPAIGN), db=dbc.TEST_DB) == stored[::-1]


@pytest.mark.parametrize('typed', AS_TYPED)
def test_delete_old_scenarios(typed):
    """Only this campaign's, but for the newest. Its results stay."""
    results = store(RESULT)
    others = [store(SCENARIO, **{CAMPAIGN_ID: OTHER_CAMPAIGN})
              for _ in range(qry.MAX_SCENARIOS + 2)]
    kept = [results, *others]
    scenarios = [store(SCENARIO) for _ in range(qry.MAX_SCENARIOS)]
    for oldest in range(3):
        qry.delete_old_scenarios(typed(CAMPAIGN), db=dbc.TEST_DB)
        assert in_database() == {
            doc[qry.ID]: doc for doc in (*kept, *scenarios[oldest:])}
        scenarios.append(store(SCENARIO))


def test_delete_a_deployment():
    kept, deleted = store(RESULT), store(RESULT)
    assert qry.delete_deployment(deleted[qry.ID], db=dbc.TEST_DB) is True
    assert in_database() == {kept[qry.ID]: kept}


@pytest.mark.parametrize('typed', AS_TYPED)
def test_delete_a_campaigns_deployments(typed):
    """Every result and scenario of it, and no other campaign's."""
    for deployment in (RESULT, RESULT, SCENARIO):
        store(deployment)
    others = [store(deployment, **{CAMPAIGN_ID: OTHER_CAMPAIGN})
              for deployment in (RESULT, SCENARIO)]
    qry.delete_deployments(typed(CAMPAIGN), db=dbc.TEST_DB)
    assert in_database() == {other[qry.ID]: other for other in others}


@pytest.mark.parametrize('deployment_id', [NOT_AN_ID, str(ObjectId()), None])
def test_an_id_with_no_deployment(deployment_id):
    """A malformed id, one no deployment has, and what a draft has."""
    stored = store(RESULT)
    assert qry.get_deployment(deployment_id, db=dbc.TEST_DB) is None
    assert qry.delete_deployment(deployment_id, db=dbc.TEST_DB) is False
    assert in_database() == {stored[qry.ID]: stored}
