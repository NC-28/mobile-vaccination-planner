"""
Queries for the deployments collection: what the optimizer recommends for a
campaign, or for a what-if scenario of it.

A deployment isn't changed once it's stored. The campaign names the one with
its current results, and deletes it once it no longer does (see
campaigns/query.py). Of its scenarios, the newest MAX_SCENARIOS are kept.
"""
from operator import itemgetter

import data.db_connect as dbc
from access.optimizer import CAMPAIGN_ID

DEPLOYMENTS_COLLECTION = 'deployments'
ID = 'id'
SETTINGS = 'settings'
IS_SCENARIO = 'is_scenario'
MAX_SCENARIOS = 20  # for each campaign


def get_deployment(deployment_id, db=dbc.SE_DB):
    """Return the deployment with this id, or None if there's none."""
    deployment = dbc.read_one(DEPLOYMENTS_COLLECTION,
                              dbc.id_filter(deployment_id), db=db)
    if deployment:
        deployment[ID] = deployment.pop(dbc.MONGO_ID)
    return deployment


def get_scenarios(campaign_id, db=dbc.SE_DB):
    """Return a campaign's what-if scenarios, oldest first."""
    scenarios = dbc.read(DEPLOYMENTS_COLLECTION, db=db, no_id=False,
                         filt={**_of(campaign_id), IS_SCENARIO: True})
    for scenario in scenarios:
        scenario[ID] = scenario.pop(dbc.MONGO_ID)
    # a generated id starts with the second it was made in
    return sorted(scenarios, key=itemgetter(ID))


def add_deployment(result, settings, is_scenario, db=dbc.SE_DB):
    """
    Store what the optimizer returned, with the settings it was given, and
    return the new deployment. Raises ValueError, with the reason, if they
    hold a number too big for MongoDB.
    """
    doc = {**result, SETTINGS: settings, IS_SCENARIO: is_scenario}
    stored = dbc.create(DEPLOYMENTS_COLLECTION, dict(doc), db=db)
    return {**doc, ID: str(stored.inserted_id)}


def delete_deployment(deployment_id, db=dbc.SE_DB):
    """Delete a deployment. Returns False if there's no such deployment."""
    return bool(dbc.delete(DEPLOYMENTS_COLLECTION,
                           dbc.id_filter(deployment_id), db=db))


def delete_old_scenarios(campaign_id, db=dbc.SE_DB):
    """Delete a campaign's scenarios, but not the newest MAX_SCENARIOS."""
    for scenario in get_scenarios(campaign_id, db=db)[:-MAX_SCENARIOS]:
        delete_deployment(scenario[ID], db=db)


def delete_deployments(campaign_id, db=dbc.SE_DB):
    """Delete a campaign's deployments, its scenarios too."""
    dbc.delete_many(DEPLOYMENTS_COLLECTION, _of(campaign_id), db=db)


def _of(campaign_id):
    """
    A filter for a campaign's deployments. They have its id in lower case,
    but MongoDB finds the campaign by one typed in capitals too.
    """
    return {CAMPAIGN_ID: campaign_id.lower()}
