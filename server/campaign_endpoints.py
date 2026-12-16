"""
The endpoints that list, create, get, edit and delete campaigns, move them
through their lifecycle, and describe the form for a new one.
"""
import hashlib
import json
from http import HTTPStatus

from flask import request
from flask_restx import Namespace, Resource, abort, fields

import campaigns.form as cmform
import campaigns.query as cmqry
import examples.form_filler as ff
from campaigns.lifecycle import (APPROVE, ARCHIVE, DEPLOY, OPTIMIZE, REOPEN,
                                 STATE_TABLE, ConflictError)
from data.checks import MAX_TEXT
from security.security import (CAMPAIGNS, CREATE, DELETE, OWNER, READ,
                               UPDATE)
from server.shared import (TOO_BIG, changes_model, check_item,
                           current_account, json_object, needs)

CAMPAIGNS_EP = '/campaigns'
CAMPAIGN_ID = '/<campaign_id>'
CAMPAIGN_ID_DOC = {'campaign_id': "The campaign's id, as the list gives it"}
FORM_EP = f'{CAMPAIGNS_EP}/form'
NO_CAMPAIGN = 'No campaign has this id'
ACTIONS = 'actions'
VERSION = 'version'
VERSION_DOC = ('The version of the campaign you were shown. If given, nothing '
               'changes unless the campaign is still the same')
VERSION_LENGTH = 16  # plenty: it only has to differ from older ones
# Optimizing isn't one of these: its results have to be saved with it, so it
# has its own endpoint, at the same kind of path, in deployment_endpoints.py.
PUBLIC_ACTIONS = (APPROVE, DEPLOY, REOPEN, ARCHIVE)
ALL_ACTIONS = (OPTIMIZE, *PUBLIC_ACTIONS)
ACTION = '/<action>'
NO_ACTION = f"The action must be one of: {', '.join(ALL_ACTIONS)}"

ns = Namespace('campaigns', description='Campaigns and their status',
               path='/')

# What a planner gives. This only documents the fields: query.py checks them.
new_campaign_model = ns.model('NewCampaign', {
    cmqry.NAME: fields.String(
        required=True, max_length=MAX_TEXT, description="Campaign name"),
    cmqry.COUNTY_FIPS: fields.String(
        required=True, description="County FIPS code", example='36007'),
    cmqry.AVAILABLE_DOSES: fields.Integer(
        required=True, min=0, description="Available vaccine doses"),
    cmqry.UNIT_IDS: fields.List(
        fields.String, required=True, min_items=1, unique=True,
        description="Ids of the mobile units that go. Each visits one site on "
                    "every day it works"),
    cmqry.FIRST_DAY: fields.Date(
        required=True, description="They go out from this day",
        example='2027-01-11'),
    cmqry.LAST_DAY: fields.Date(
        required=True, description="To this one, at most a year later",
        example='2027-01-12'),
    cmqry.RADIUS_KM: fields.Float(
        required=True, description="Service radius in km"),
    cmqry.OBJECTIVE: fields.String(
        enum=cmqry.OBJECTIVES, default=cmqry.MAX_COVERAGE,
        description="Optimization objective"),
})

campaign_changes_model = changes_model(
    ns, 'CampaignChanges', new_campaign_model)

campaign_model = ns.clone('Campaign', new_campaign_model, {
    cmqry.ID: fields.String(description="Campaign id"),
    OWNER: fields.String(description="Username of whoever added it"),
    cmqry.STATUS: fields.String(
        enum=list(STATE_TABLE), description="Set by the server"),
    cmqry.DEPLOYMENT_ID: fields.String(
        description="Id of its current results, or null for a draft"),
    ACTIONS: fields.List(
        fields.String(enum=ALL_ACTIONS),
        description="Which of these the campaign allows now"),
    VERSION: fields.String(
        description="Different whenever the campaign is. Send it back as "
                    f"?{VERSION}= with a change"),
})

CAMPAIGNS_RESP = 'Campaigns'
campaigns_model = ns.model('Campaigns', {
    CAMPAIGNS_RESP: fields.List(fields.Nested(campaign_model)),
})

form_field_model = ns.model('FormField', {
    ff.FLD_NM: fields.String(
        required=True, description="The campaign field it fills in"),
    ff.QSTN: fields.String(required=True, description="Its label"),
    ff.INPUT_TYPE: fields.String(
        enum=[ff.NUMERIC, ff.DATE],
        description="Given if it takes a number or a date"),
    ff.MULTI: fields.Boolean(
        description="Given if it takes a list: of ids, for the mobile units"),
    ff.TYPECAST: fields.String(
        enum=[ff.INT], description="Given if the number has to be whole"),
    ff.LOW_VAL: fields.Integer(
        description="The lowest number that makes sense"),
    ff.CHOICES: fields.Raw(
        description="The values it can have, each with its label",
        example={'36007': 'Broome'}),
    ff.DEFAULT: fields.Raw(description="The value to start with"),
    cmform.DOSES_PER_SITE: fields.Integer(
        description="Given for the doses: how many of them a site takes"),
})

FORM_RESP = 'Form'
form_model = ns.model('CampaignForm', {
    FORM_RESP: fields.List(fields.Nested(form_field_model)),
})


def get_campaign(campaign_id):
    return check_item(cmqry.get_campaign(campaign_id), NO_CAMPAIGN)


def version_of(campaign):
    """A short code for a campaign as it is now, worked out from its fields."""
    as_text = json.dumps(campaign, sort_keys=True)
    return hashlib.sha256(as_text.encode()).hexdigest()[:VERSION_LENGTH]


def check_version(campaign):
    """
    Answer with a 409 if the request says which version of a campaign the
    person was shown and it has changed since.
    """
    shown = request.args.get(VERSION)
    if shown is not None and shown != version_of(campaign):
        abort(HTTPStatus.CONFLICT, cmqry.CHANGED)


def get_campaign_to_change(campaign_id):
    campaign = get_campaign(campaign_id)
    check_version(campaign)
    return campaign


def as_shown(campaign):
    """
    A campaign with its version, and with which of ALL_ACTIONS it allows now,
    so the frontend can offer them without knowing the lifecycle's rules.
    """
    # none for an unknown status, so one bad campaign can't break the list
    allowed = STATE_TABLE.get(campaign.get(cmqry.STATUS), {})
    return {**campaign,
            ACTIONS: [action for action in ALL_ACTIONS if action in allowed],
            VERSION: version_of(campaign)}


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
    @needs(CAMPAIGNS, READ)
    @ns.response(HTTPStatus.OK, 'The campaigns', campaigns_model)
    def get(self):
        """
        Returns every campaign of yours.
        """
        campaigns = cmqry.get_campaigns(current_account())
        return {CAMPAIGNS_RESP: [as_shown(campaign) for campaign in campaigns]}

    @needs(CAMPAIGNS, CREATE)
    @ns.expect(new_campaign_model)
    @ns.response(HTTPStatus.CREATED, 'The new campaign', campaign_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the campaign is invalid')
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def post(self):
        """
        Creates a campaign, as a draft, and returns it with its id.
        """
        campaign_id = try_change(cmqry.add_campaign, json_object(),
                                 current_account())
        return as_shown(get_campaign(campaign_id)), HTTPStatus.CREATED


@ns.route(FORM_EP)
class CampaignForm(Resource):
    """
    Describes the form for a new campaign.
    """
    @ns.response(HTTPStatus.OK, 'The fields, in order', form_model)
    def get(self):
        """
        Returns each field's label, and what it can be filled in with.
        """
        return {FORM_RESP: cmform.get_form()}


@ns.route(CAMPAIGNS_EP + CAMPAIGN_ID)
@ns.doc(params=CAMPAIGN_ID_DOC)
@ns.response(HTTPStatus.NOT_FOUND, NO_CAMPAIGN)
class Campaign(Resource):
    """
    Gets, edits or deletes one campaign.
    """
    @needs(CAMPAIGNS, READ)
    @ns.response(HTTPStatus.OK, 'The campaign', campaign_model)
    def get(self, campaign_id):
        """
        Returns one campaign.
        """
        return as_shown(get_campaign(campaign_id))

    @needs(CAMPAIGNS, UPDATE)
    @ns.doc(params={VERSION: VERSION_DOC})
    @ns.expect(campaign_changes_model)
    @ns.response(HTTPStatus.OK, 'The edited campaign', campaign_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the change is invalid')
    @ns.response(HTTPStatus.CONFLICT, "Why it can't be edited right now")
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def put(self, campaign_id):
        """
        Edits a campaign. Send only the fields to change. Changing any but
        the name makes it a draft again.
        """
        campaign = get_campaign_to_change(campaign_id)
        changes = json_object()
        return as_shown(try_change(cmqry.update_campaign, campaign, changes))

    @needs(CAMPAIGNS, DELETE)
    @ns.doc(params={VERSION: VERSION_DOC})
    @ns.response(HTTPStatus.NO_CONTENT, 'Deleted')
    @ns.response(HTTPStatus.CONFLICT, cmqry.CHANGED)
    def delete(self, campaign_id):
        """
        Deletes a campaign, whatever its status.
        """
        if cmqry.get_campaign(campaign_id):
            get_campaign_to_change(campaign_id)
        # if it's gone already, it may still have results to delete
        if not cmqry.delete_campaign(campaign_id):
            abort(HTTPStatus.NOT_FOUND, NO_CAMPAIGN)
        return '', HTTPStatus.NO_CONTENT


@ns.route(CAMPAIGNS_EP + CAMPAIGN_ID + ACTION)
@ns.doc(params={**CAMPAIGN_ID_DOC,
                'action': {'description': 'What to do with the campaign',
                           'enum': list(PUBLIC_ACTIONS)}})
class CampaignAction(Resource):
    """
    Moves a campaign through its lifecycle.
    """
    @needs(CAMPAIGNS, UPDATE)
    @ns.doc(params={VERSION: VERSION_DOC})
    @ns.response(HTTPStatus.OK, 'The campaign, with its new status',
                 campaign_model)
    @ns.response(HTTPStatus.NOT_FOUND, f'{NO_CAMPAIGN}, or {NO_ACTION}')
    @ns.response(HTTPStatus.CONFLICT, "Why it can't be done right now")
    def post(self, campaign_id, action):
        """
        Approves, deploys, reopens or archives a campaign.
        """
        if action not in PUBLIC_ACTIONS:
            abort(HTTPStatus.NOT_FOUND, NO_ACTION)
        campaign = get_campaign_to_change(campaign_id)
        return as_shown(try_change(cmqry.apply_action, campaign, action))
