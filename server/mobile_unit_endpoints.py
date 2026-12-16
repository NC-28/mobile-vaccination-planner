"""
The endpoints that list, add, get, update and delete mobile units, the
vehicles and teams that run clinics.
"""
from http import HTTPStatus

from flask_restx import Namespace, Resource, abort, fields

import mobile_units.query as muqry
from data.checks import MAX_TEXT
from security.security import (CREATE, DELETE, MOBILE_UNITS, OWNER, READ,
                               UPDATE)
from server.shared import (TOO_BIG, changes_model, check_item,
                           current_account, json_object, needs)
from server.site_endpoints import hours_model, point_model

UNITS_EP = '/mobile-units'
UNIT_ID = '/<unit_id>'
UNIT_ID_DOC = {'unit_id': "The mobile unit's id, as the list gives it"}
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

unit_changes_model = changes_model(ns, 'MobileUnitChanges', new_unit_model)

unit_model = ns.clone('MobileUnit', new_unit_model, {
    muqry.ID: fields.String(description="Mobile unit id"),
    OWNER: fields.String(description="Username of whoever added it")})

UNITS_RESP = 'Units'
units_model = ns.model('MobileUnits', {
    UNITS_RESP: fields.List(fields.Nested(unit_model)),
})


def get_unit(unit_id):
    return check_item(muqry.get_unit(unit_id), NO_UNIT)


@ns.route(UNITS_EP)
class MobileUnits(Resource):
    """
    Lists the mobile units, and adds new ones.
    """
    @needs(MOBILE_UNITS, READ)
    @ns.response(HTTPStatus.OK, 'The mobile units', units_model)
    def get(self):
        """
        Returns every mobile unit of yours, active or not.
        """
        return {UNITS_RESP: muqry.get_units(current_account())}

    @needs(MOBILE_UNITS, CREATE)
    @ns.expect(new_unit_model)
    @ns.response(HTTPStatus.CREATED, 'The new mobile unit', unit_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the mobile unit is invalid')
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def post(self):
        """
        Adds a mobile unit and returns it with its id.
        """
        unit = json_object()
        try:
            unit_id = muqry.add_unit(unit, current_account())
        except ValueError as err:
            abort(HTTPStatus.BAD_REQUEST, str(err))
        return get_unit(unit_id), HTTPStatus.CREATED


@ns.route(UNITS_EP + UNIT_ID)
@ns.doc(params=UNIT_ID_DOC)
@ns.response(HTTPStatus.NOT_FOUND, NO_UNIT)
class MobileUnit(Resource):
    """
    Gets, updates or deletes one mobile unit.
    """
    @needs(MOBILE_UNITS, READ)
    @ns.response(HTTPStatus.OK, 'The mobile unit', unit_model)
    def get(self, unit_id):
        """
        Returns one mobile unit.
        """
        return get_unit(unit_id)

    @needs(MOBILE_UNITS, UPDATE)
    @ns.expect(unit_changes_model)
    @ns.response(HTTPStatus.OK, 'The updated mobile unit', unit_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the change is invalid')
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def put(self, unit_id):
        """
        Updates a mobile unit. Send only the fields to change.
        """
        get_unit(unit_id)
        changes = json_object()
        try:
            muqry.update_unit(unit_id, changes)
        except ValueError as err:
            abort(HTTPStatus.BAD_REQUEST, str(err))
        return get_unit(unit_id)  # 404 if it was deleted meanwhile

    @needs(MOBILE_UNITS, DELETE)
    @ns.response(HTTPStatus.NO_CONTENT, 'Deleted')
    def delete(self, unit_id):
        """
        Deletes a mobile unit.
        """
        get_unit(unit_id)
        if not muqry.delete_unit(unit_id):  # it was deleted meanwhile
            abort(HTTPStatus.NOT_FOUND, NO_UNIT)
        return '', HTTPStatus.NO_CONTENT
