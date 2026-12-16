"""
The endpoints that list, add, get, update and delete mobile units, the
vehicles and teams that run clinics.
"""
from http import HTTPStatus

from flask_restx import Namespace, Resource, abort, fields

import mobile_units.query as muqry
from data.checks import MAX_TEXT
from security.security import OWNER
from server.shared import TOO_BIG, current_account, json_object
from server.site_endpoints import hours_model, point_model

UNITS_EP = '/mobile-units'
UNIT_ID = '/<unit_id>'
NO_UNIT = 'No mobile unit has this id'

ns = Namespace('mobile-units', description='The vehicles that run clinics',
               path='/')

# What a unit takes. This only documents the fields: query.py checks them.
new_unit_model = ns.model('NewMobileUnit', {
    muqry.NAME: fields.String(
        required=True, max_length=MAX_TEXT, description="Mobile unit name"),
    muqry.DOSE_CAPACITY: fields.Integer(
        required=True, min=1,
        description="The most doses it can give in a campaign"),
    muqry.ACTIVE: fields.Boolean(
        required=True, description="Whether it can be sent out"),
    muqry.OPERATING_WINDOW: fields.Nested(
        hours_model, required=True, description="When it works"),
    muqry.BASE_LOCATION: fields.Nested(
        point_model, required=True, description="Where its routes start"),
})

unit_model = ns.clone('MobileUnit', new_unit_model, {
    muqry.ID: fields.String(description="Mobile unit id"),
    OWNER: fields.String(description="Username of whoever added it")})

UNITS_RESP = 'Units'
units_model = ns.model('MobileUnits', {
    UNITS_RESP: fields.List(fields.Nested(unit_model)),
})


def get_unit(unit_id):
    unit = muqry.get_unit(unit_id)
    if not unit:
        abort(HTTPStatus.NOT_FOUND, NO_UNIT)
    return unit


@ns.route(UNITS_EP)
class MobileUnits(Resource):
    """
    Lists the mobile units, and adds new ones.
    """
    @ns.response(HTTPStatus.OK, 'The mobile units', units_model)
    def get(self):
        """
        Returns every mobile unit of yours, active or not.
        """
        return {UNITS_RESP: muqry.get_units(current_account())}

    @ns.expect(new_unit_model)
    @ns.response(HTTPStatus.CREATED, 'The new mobile unit', unit_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the mobile unit is invalid')
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def post(self):
        """
        Adds a mobile unit and returns it with its id.
        """
        owner = current_account()
        unit = json_object()
        try:
            unit_id = muqry.add_unit(unit, owner)
        except ValueError as err:
            abort(HTTPStatus.BAD_REQUEST, str(err))
        return get_unit(unit_id), HTTPStatus.CREATED


@ns.route(UNITS_EP + UNIT_ID)
@ns.response(HTTPStatus.NOT_FOUND, NO_UNIT)
class MobileUnit(Resource):
    """
    Gets, updates or deletes one mobile unit.
    """
    @ns.response(HTTPStatus.OK, 'The mobile unit', unit_model)
    def get(self, unit_id):
        """
        Returns one mobile unit.
        """
        return get_unit(unit_id)

    @ns.expect(new_unit_model)
    @ns.response(HTTPStatus.OK, 'The updated mobile unit', unit_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the change is invalid')
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def put(self, unit_id):
        """
        Updates a mobile unit. Send only the fields to change.
        """
        changes = json_object()
        try:
            muqry.update_unit(unit_id, changes)
        except ValueError as err:
            abort(HTTPStatus.BAD_REQUEST, str(err))
        return get_unit(unit_id)  # 404 if there was no unit to update

    @ns.response(HTTPStatus.NO_CONTENT, 'Deleted')
    def delete(self, unit_id):
        """
        Deletes a mobile unit.
        """
        if not muqry.delete_unit(unit_id):
            abort(HTTPStatus.NOT_FOUND, NO_UNIT)
        return '', HTTPStatus.NO_CONTENT
