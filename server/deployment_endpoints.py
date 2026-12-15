"""
The endpoints that run the optimizer on a campaign and show what it
recommends.
"""
from http import HTTPStatus

from flask_restx import Namespace, Resource, abort, fields

import access.optimizer as optimizer
import campaigns.query as cmqry
import candidate_sites.query as csqry
import data.db_connect as dbc
import deployments.query as dpqry
from campaigns.lifecycle import OPTIMIZE
from deployments.optimize import optimize_campaign
from server.campaign_endpoints import (CAMPAIGN_ID, CAMPAIGNS_EP, NO_CAMPAIGN,
                                       get_campaign, new_campaign_model,
                                       try_change)
from server.site_endpoints import point_model

OPTIMIZE_EP = f'{CAMPAIGNS_EP}{CAMPAIGN_ID}/{OPTIMIZE}'
DEPLOYMENT_EP = f'{CAMPAIGNS_EP}{CAMPAIGN_ID}/deployment'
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
    'doses': fields.Integer(description="Doses to send there"),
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

settings_model = ns.model('Settings', {
    field: new_campaign_model[field] for field in cmqry.SETTINGS})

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
