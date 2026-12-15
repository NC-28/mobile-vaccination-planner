"""
The endpoints that list, create, get, edit and delete campaigns.
"""
from http import HTTPStatus

from flask_restx import Namespace, Resource, abort, fields

import campaigns.query as cmqry
from campaigns.lifecycle import STATE_TABLE, ConflictError
from server.shared import TOO_BIG, json_object

CAMPAIGNS_EP = '/campaigns'
CAMPAIGN_ID = '/<campaign_id>'
NO_CAMPAIGN = 'No campaign has this id'

ns = Namespace('campaigns', description='Campaigns and their status',
               path='/')

# What a planner gives. This only documents the fields: query.py checks them.
new_campaign_model = ns.model('NewCampaign', {
    cmqry.NAME: fields.String(required=True, description="Campaign name"),
    cmqry.COUNTY_FIPS: fields.String(
        required=True, description="County FIPS code", example='36007'),
    cmqry.AVAILABLE_DOSES: fields.Integer(
        required=True, min=0, description="Available vaccine doses"),
    cmqry.MOBILE_UNITS: fields.Integer(
        required=True, min=0, description="Number of mobile units"),
    cmqry.MAX_SITES: fields.Integer(
        required=True, min=0, description="Maximum deployment sites"),
    cmqry.RADIUS_KM: fields.Float(
        required=True, description="Service radius in km"),
    cmqry.OBJECTIVE: fields.String(
        required=True, enum=cmqry.OBJECTIVES,
        description="Optimization objective"),
})

campaign_model = ns.clone('Campaign', new_campaign_model, {
    cmqry.ID: fields.String(description="Campaign id"),
    cmqry.STATUS: fields.String(
        enum=list(STATE_TABLE), description="Set by the server"),
})

CAMPAIGNS_RESP = 'Campaigns'
campaigns_model = ns.model('Campaigns', {
    CAMPAIGNS_RESP: fields.List(fields.Nested(campaign_model)),
})


def get_campaign(campaign_id):
    campaign = cmqry.get_campaign(campaign_id)
    if not campaign:
        abort(HTTPStatus.NOT_FOUND, NO_CAMPAIGN)
    return campaign


def try_change(change, *args):
    """
    Make a change. If it's refused, answer with the reason: 400 if it's
    invalid, 409 if the campaign can't be changed right now.
    """
    try:
        return change(*args)
    except ValueError as err:
        abort(HTTPStatus.BAD_REQUEST, str(err))
    except ConflictError as err:
        abort(HTTPStatus.CONFLICT, str(err))


@ns.route(CAMPAIGNS_EP)
class Campaigns(Resource):
    """
    Lists the campaigns, and creates new ones.
    """
    @ns.response(HTTPStatus.OK, 'The campaigns', campaigns_model)
    def get(self):
        """
        Returns every campaign.
        """
        return {CAMPAIGNS_RESP: cmqry.get_campaigns()}

    @ns.expect(new_campaign_model)
    @ns.response(HTTPStatus.CREATED, 'The new campaign', campaign_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the campaign is invalid')
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def post(self):
        """
        Creates a campaign, as a draft, and returns it with its id.
        """
        campaign_id = try_change(cmqry.add_campaign, json_object())
        return get_campaign(campaign_id), HTTPStatus.CREATED


@ns.route(CAMPAIGNS_EP + CAMPAIGN_ID)
@ns.response(HTTPStatus.NOT_FOUND, NO_CAMPAIGN)
class Campaign(Resource):
    """
    Gets, edits or deletes one campaign.
    """
    @ns.response(HTTPStatus.OK, 'The campaign', campaign_model)
    def get(self, campaign_id):
        """
        Returns one campaign.
        """
        return get_campaign(campaign_id)

    @ns.expect(new_campaign_model)
    @ns.response(HTTPStatus.OK, 'The edited campaign', campaign_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the change is invalid')
    @ns.response(HTTPStatus.CONFLICT, "Why it can't be edited right now")
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def put(self, campaign_id):
        """
        Edits a campaign. Send only the fields to change. Changing any but
        the name makes it a draft again.
        """
        changes = json_object()
        campaign = get_campaign(campaign_id)
        return try_change(cmqry.update_campaign, campaign, changes)

    @ns.response(HTTPStatus.NO_CONTENT, 'Deleted')
    def delete(self, campaign_id):
        """
        Deletes a campaign, whatever its status.
        """
        if not cmqry.delete_campaign(campaign_id):
            abort(HTTPStatus.NOT_FOUND, NO_CAMPAIGN)
        return '', HTTPStatus.NO_CONTENT
