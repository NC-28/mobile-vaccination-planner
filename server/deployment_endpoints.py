"""
The endpoints that run the optimizer on a campaign, or on a what-if scenario
of it, show what it recommends, and which mobile unit goes where.
"""
from http import HTTPStatus

from flask_restx import Namespace, Resource, abort, fields

import access.optimizer as optimizer
import campaigns.query as cmqry
import candidate_sites.query as csqry
import data.db_connect as dbc
import deployments.query as dpqry
import deployments.route as route
from campaigns.lifecycle import OPTIMIZE
from data.checks import END, START
from deployments.optimize import optimize_campaign, simulate_campaign
from routing.schedule import VISIT_DATE
from security.security import CAMPAIGNS, OWNER, READ, UPDATE
from server.campaign_endpoints import (CAMPAIGN_ID, CAMPAIGN_ID_DOC,
                                       CAMPAIGNS_EP, NO_CAMPAIGN, VERSION,
                                       VERSION_DOC, get_campaign,
                                       get_campaign_to_change,
                                       new_campaign_model, try_change)
from server.mobile_unit_endpoints import unit_model
from server.shared import TOO_BIG, check_item, json_object, needs
from server.site_endpoints import point_model

OPTIMIZE_EP = f'{CAMPAIGNS_EP}{CAMPAIGN_ID}/{OPTIMIZE}'
DEPLOYMENT_EP = f'{CAMPAIGNS_EP}{CAMPAIGN_ID}/deployment'
SIMULATE_EP = f'{CAMPAIGNS_EP}{CAMPAIGN_ID}/simulate'
SCENARIOS_EP = f'{CAMPAIGNS_EP}{CAMPAIGN_ID}/scenarios'
DEPLOYMENT_ID = '/<deployment_id>'
DEPLOYMENT_ID_DOC = {'deployment_id': "The id of a campaign's results or of "
                                      "a scenario, not the campaign's"}
ROUTE_EP = f'/deployments{DEPLOYMENT_ID}/route'
NO_DEPLOYMENT = 'No results or scenario has this id'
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
    cmqry.UNIT_IDS: fields.List(
        fields.String, min_items=1, unique=True,
        description="Ids of the mobile units that go"),
    cmqry.FIRST_DAY: fields.Date(example='2027-01-11'),
    cmqry.LAST_DAY: fields.Date(example='2027-01-12'),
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

visit_model = ns.clone('Visit', selected_site_model, {
    VISIT_DATE: fields.Date(example='2027-01-11'),
    START: fields.String(description="When the visit starts", example='09:00'),
    END: fields.String(description="When it ends", example='17:00'),
    route.DISTANCE_KM: fields.Float(
        description="From the last site, or from the unit's base"),
})

unassigned_site_model = ns.clone('UnassignedSite', selected_site_model, {
    route.REASON: fields.String(description="Why no mobile unit visits it"),
})

unit_route_model = ns.model('UnitRoute', {
    route.UNIT: fields.Nested(unit_model),
    optimizer.DOSES: fields.Integer(description="Doses to take along"),
    route.DISTANCE_KM: fields.Float(
        description="In a straight line, without the trip home"),
    route.VISITS: fields.List(
        fields.Nested(visit_model), description="One a day, in order"),
})

route_model = ns.model('Route', {
    route.DEPLOYMENT_ID: fields.String,
    route.ROUTES: fields.List(
        fields.Nested(unit_route_model),
        description="For each mobile unit in the settings that can still go"),
    route.UNASSIGNED: fields.List(
        fields.Nested(unassigned_site_model),
        description="The chosen sites that get no visit"),
})


@ns.route(OPTIMIZE_EP)
@ns.doc(params=CAMPAIGN_ID_DOC)
@ns.response(HTTPStatus.NOT_FOUND, NO_CAMPAIGN)
class CampaignOptimize(Resource):
    """
    Runs the optimizer on a campaign.
    """
    @needs(CAMPAIGNS, UPDATE)
    @ns.doc(params={VERSION: VERSION_DOC})
    @ns.response(HTTPStatus.CREATED, 'The results', deployment_model)
    @ns.response(HTTPStatus.BAD_REQUEST, "Why its settings can't be used")
    @ns.response(HTTPStatus.CONFLICT, "Why it can't be done right now")
    def post(self, campaign_id):
        """
        Chooses a campaign's sites and doses, and marks it Optimized.
        """
        campaign = get_campaign_to_change(campaign_id)
        return try_change(optimize_campaign, campaign), HTTPStatus.CREATED


@ns.route(DEPLOYMENT_EP)
@ns.doc(params=CAMPAIGN_ID_DOC)
class CampaignDeployment(Resource):
    """
    A campaign's current results.
    """
    @needs(CAMPAIGNS, READ)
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
@ns.doc(params=CAMPAIGN_ID_DOC)
@ns.response(HTTPStatus.NOT_FOUND, NO_CAMPAIGN)
class CampaignSimulation(Resource):
    """
    Runs the optimizer on a campaign with some settings changed.
    """
    @needs(CAMPAIGNS, UPDATE)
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
        campaign = get_campaign(campaign_id)
        changes = json_object()
        return (try_change(simulate_campaign, campaign, changes),
                HTTPStatus.CREATED)


@ns.route(SCENARIOS_EP)
@ns.doc(params=CAMPAIGN_ID_DOC)
@ns.response(HTTPStatus.NOT_FOUND, NO_CAMPAIGN)
class CampaignScenarios(Resource):
    """
    A campaign's what-if scenarios.
    """
    @needs(CAMPAIGNS, READ)
    @ns.response(HTTPStatus.OK, 'The scenarios', scenarios_model)
    def get(self, campaign_id):
        """
        Returns a campaign's scenarios, oldest first, to compare them.
        """
        campaign = get_campaign(campaign_id)
        return {SCENARIOS_RESP: dpqry.get_scenarios(campaign[cmqry.ID])}


@ns.route(ROUTE_EP)
@ns.doc(params=DEPLOYMENT_ID_DOC)
@ns.response(HTTPStatus.NOT_FOUND, NO_DEPLOYMENT)
class DeploymentRoute(Resource):
    """
    Who visits the chosen sites, and when.
    """
    @needs(CAMPAIGNS, READ)
    @ns.response(HTTPStatus.OK, 'The route', route_model)
    def get(self, deployment_id):
        """
        Returns the route of each mobile unit, for a campaign's results or a
        scenario. It's worked out with the units and the sites' opening hours
        as they are now.
        """
        deployment = dpqry.get_deployment(deployment_id)
        # it's whoever's campaign it is
        campaign = check_item(deployment and cmqry.get_campaign(
            deployment[optimizer.CAMPAIGN_ID]), NO_DEPLOYMENT)
        return route.plan_route(deployment, campaign[OWNER])
