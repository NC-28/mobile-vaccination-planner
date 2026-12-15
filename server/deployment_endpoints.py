"""
The endpoints that run the optimizer on a campaign, or on a what-if scenario
of it, and show what it recommends.
"""
from http import HTTPStatus

from flask_restx import Namespace, Resource, abort, fields

import access.optimizer as optimizer
import campaigns.query as cmqry
import candidate_sites.query as csqry
import data.db_connect as dbc
import deployments.query as dpqry
from campaigns.lifecycle import OPTIMIZE
from deployments.optimize import optimize_campaign, simulate_campaign
from server.campaign_endpoints import (CAMPAIGN_ID, CAMPAIGNS_EP, NO_CAMPAIGN,
                                       get_campaign, new_campaign_model,
                                       try_change)
from server.shared import TOO_BIG, json_object
from server.site_endpoints import point_model

OPTIMIZE_EP = f'{CAMPAIGNS_EP}{CAMPAIGN_ID}/{OPTIMIZE}'
DEPLOYMENT_EP = f'{CAMPAIGNS_EP}{CAMPAIGN_ID}/deployment'
SIMULATE_EP = f'{CAMPAIGNS_EP}{CAMPAIGN_ID}/simulate'
SCENARIOS_EP = f'{CAMPAIGNS_EP}{CAMPAIGN_ID}/scenarios'
NO_RESULTS = ("This campaign has no results: it was never optimized, or it's "
              'a draft again')

ns = Namespace('deployments', description='What the optimizer recommends',
               path='/')

# What the optimizer returns, with the settings it was given and where the
# sites are: see docs/access_contract.md
selected_site_model = ns.model('SelectedSite', {
    optimizer.SITE_ID: fields.String(description="Candidate site id"),
    csqry.NAME: fields.String,
    csqry.ADDRESS: fields.String,
    dbc.LOCATION: fields.Nested(point_model),
    'new_area_ids': fields.List(
        fields.String, description="The areas it gives access to"),
    'gain': fields.Integer(description="People in those areas"),
    optimizer.DOSES: fields.Integer(description="Doses to send there"),
})

metrics_model = ns.model('Metrics', {
    'baseline_coverage_pct': fields.Float(
        description="% of the county's people with access before"),
    'post_coverage_pct': fields.Float(description="% with access after"),
    'additional_population': fields.Integer(
        description="People who gain access"),
    'doses_allocated': fields.Integer,
    'doses_unused': fields.Integer,
    'sites_selected': fields.Integer,
})

# What a scenario can change. deployments/optimize.py checks them.
changes_model = ns.model('Changes', {
    cmqry.AVAILABLE_DOSES: fields.Integer(min=0),
    cmqry.MOBILE_UNITS: fields.Integer(min=0),
    cmqry.MAX_SITES: fields.Integer(min=0),
    cmqry.RADIUS_KM: fields.Float(description="Service radius in km"),
    optimizer.UNAVAILABLE_SITE_IDS: fields.List(
        fields.String,
        description="The county's candidate sites that can't be used"),
})

settings_model = ns.model('Settings', {
    **changes_model,
    **{field: new_campaign_model[field] for field in cmqry.SETTINGS}})

deployment_model = ns.model('Deployment', {
    dpqry.ID: fields.String(description="Deployment id"),
    optimizer.CAMPAIGN_ID: fields.String,
    dpqry.IS_SCENARIO: fields.Boolean(
        description="Whether it's a what-if, not the campaign's results"),
    dpqry.SETTINGS: fields.Nested(
        settings_model, description="What the optimizer was run with"),
    optimizer.SELECTED_SITES: fields.List(
        fields.Nested(selected_site_model),
        description="The sites it chose, in order"),
    'metrics': fields.Nested(metrics_model),
})

SCENARIOS_RESP = 'Scenarios'
scenarios_model = ns.model('Scenarios', {
    SCENARIOS_RESP: fields.List(fields.Nested(deployment_model)),
})


@ns.route(OPTIMIZE_EP)
@ns.response(HTTPStatus.NOT_FOUND, NO_CAMPAIGN)
class CampaignOptimize(Resource):
    """
    Runs the optimizer on a campaign.
    """
    @ns.response(HTTPStatus.CREATED, 'The results', deployment_model)
    @ns.response(HTTPStatus.BAD_REQUEST, "Why its settings can't be used")
    @ns.response(HTTPStatus.CONFLICT, "Why it can't be done right now")
    def post(self, campaign_id):
        """
        Chooses a campaign's sites and doses, and marks it Optimized.
        """
        campaign = get_campaign(campaign_id)
        return try_change(optimize_campaign, campaign), HTTPStatus.CREATED


@ns.route(DEPLOYMENT_EP)
class CampaignDeployment(Resource):
    """
    A campaign's current results.
    """
    @ns.response(HTTPStatus.OK, 'The results', deployment_model)
    @ns.response(HTTPStatus.NOT_FOUND, f'{NO_CAMPAIGN}, or {NO_RESULTS}')
    def get(self, campaign_id):
        """
        Returns the sites and doses the optimizer chose for a campaign.
        """
        campaign = get_campaign(campaign_id)
        results = dpqry.get_deployment(campaign.get(cmqry.DEPLOYMENT_ID))
        if not results:
            abort(HTTPStatus.NOT_FOUND, NO_RESULTS)
        return results


@ns.route(SIMULATE_EP)
@ns.response(HTTPStatus.NOT_FOUND, NO_CAMPAIGN)
class CampaignSimulation(Resource):
    """
    Runs the optimizer on a campaign with some settings changed.
    """
    @ns.expect(changes_model)
    @ns.response(HTTPStatus.CREATED, 'The scenario', deployment_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why a change is invalid')
    @ns.response(HTTPStatus.CONFLICT, cmqry.CHANGED)
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def post(self, campaign_id):
        """
        Shows what other settings would lead to, and saves it as a scenario.
        Send only the settings to change. The campaign and its results stay
        as they are.
        """
        changes = json_object()
        campaign = get_campaign(campaign_id)
        return (try_change(simulate_campaign, campaign, changes),
                HTTPStatus.CREATED)


@ns.route(SCENARIOS_EP)
@ns.response(HTTPStatus.NOT_FOUND, NO_CAMPAIGN)
class CampaignScenarios(Resource):
    """
    A campaign's what-if scenarios.
    """
    @ns.response(HTTPStatus.OK, 'The scenarios', scenarios_model)
    def get(self, campaign_id):
        """
        Returns a campaign's scenarios, oldest first, to compare them.
        """
        campaign = get_campaign(campaign_id)
        return {SCENARIOS_RESP: dpqry.get_scenarios(campaign[cmqry.ID])}
