"""
The endpoints that list, add, update and delete sites: existing vaccination
sites, and candidate sites, where a mobile clinic could go.
"""
from http import HTTPStatus

from flask_restx import Namespace, Resource, abort, fields

import candidate_sites.query as csqry
import data.db_connect as dbc
import vaccination_sites.query as vsqry
from data.checks import DAYS, END, MAX_TEXT, START, WEEK
from geo.points import POINT
from security.security import (CANDIDATE_SITES, CREATE, DELETE, OWNER, READ,
                               UPDATE, VACCINATION_SITES)
from server.shared import (COUNTY_ARG, LOADED, NO_COUNTY, TOO_BIG,
                           changes_model, check_item, county_arg,
                           current_account, json_object, needs)

SITES_EP = '/vaccination-sites'
CANDIDATES_EP = '/candidate-sites'
SITES_RESP = 'Sites'
SITE_ID = '/<site_id>'
SITE_ID_DOC = {'site_id': "The site's id, as the lists of sites give it"}
NO_SITE = 'No site has this id'
COUNTY_DOC = {COUNTY_ARG: {'description': 'County FIPS code, e.g. 36061',
                           'required': True}}

ns = Namespace('sites', description='Vaccination sites and candidate sites',
               path='/')

point_model = ns.model('Point', {
    'type': fields.String(required=True, enum=[POINT]),
    'coordinates': fields.List(
        fields.Float, required=True, min_items=2, max_items=2,
        description="[longitude, latitude]"),
})

hours_model = ns.model('Hours', {
    DAYS: fields.List(
        fields.String(enum=WEEK), required=True, min_items=1,
        example=['Mon', 'Wed', 'Sat']),
    START: fields.String(
        required=True, description="On each day, as HH:MM", example='09:00'),
    END: fields.String(
        required=True, description="After the start", example='17:00'),
})

# What a site takes. These only document the fields: query.py checks them.
SITE_FIELDS = {  # the ones both site types have
    vsqry.NAME: fields.String(
        required=True, max_length=MAX_TEXT, description="Site name"),
    vsqry.ADDRESS: fields.String(
        required=True, max_length=MAX_TEXT,
        description="Street address, or blank if unknown"),
    vsqry.STATE_FIPS: fields.String(
        required=True, description="State FIPS code", example='36'),
    vsqry.COUNTY_FIPS: fields.String(
        required=True, description="County FIPS code", example='36007'),
    dbc.LOCATION: fields.Nested(point_model, required=True),
    vsqry.CAPACITY: fields.Integer(
        required=True, min=0, description="Vaccine doses"),
}

# What the server adds to both
ADDED_FIELDS = {
    vsqry.ID: fields.String(description="Site id"),
    OWNER: fields.String(
        description="Username of whoever added it. The loaded sites have "
                    "none"),
}

new_vaccination_site_model = ns.model('NewVaccinationSite', {
    **SITE_FIELDS,
    vsqry.ACTIVE: fields.Boolean(
        required=True, description="Whether the site is open"),
})

vaccination_site_changes_model = changes_model(
    ns, 'VaccinationSiteChanges', new_vaccination_site_model)

vaccination_site_model = ns.clone(
    'VaccinationSite', new_vaccination_site_model, ADDED_FIELDS)

vaccination_sites_model = ns.model('VaccinationSites', {
    SITES_RESP: fields.List(fields.Nested(vaccination_site_model)),
})

new_candidate_site_model = ns.model('NewCandidateSite', {
    **SITE_FIELDS,
    csqry.SITE_TYPE: fields.String(required=True, enum=csqry.SITE_TYPES),
    csqry.AVAILABILITY: fields.Nested(
        hours_model,
        description="When the site can host a clinic. Null clears it"),
})

candidate_site_changes_model = changes_model(
    ns, 'CandidateSiteChanges', new_candidate_site_model)

candidate_site_model = ns.clone(
    'CandidateSite', new_candidate_site_model, ADDED_FIELDS)

candidate_sites_model = ns.model('CandidateSites', {
    SITES_RESP: fields.List(fields.Nested(candidate_site_model)),
})


# The steps both site types share. qry is the site type's query module.

def get_site(qry, site_id):
    return check_item(qry.get_site(site_id), NO_SITE)


def add_site(qry):
    site = json_object()
    try:
        site_id = qry.add_site(site, current_account())
    except ValueError as err:
        abort(HTTPStatus.BAD_REQUEST, str(err))
    return get_site(qry, site_id), HTTPStatus.CREATED


def update_site(qry, site_id):
    get_site(qry, site_id)
    changes = json_object()
    try:
        qry.update_site(site_id, changes)
    except ValueError as err:
        abort(HTTPStatus.BAD_REQUEST, str(err))
    return get_site(qry, site_id)  # 404 if it was deleted meanwhile


def delete_site(qry, site_id):
    get_site(qry, site_id)
    if not qry.delete_site(site_id):  # it was deleted meanwhile
        abort(HTTPStatus.NOT_FOUND, NO_SITE)
    return '', HTTPStatus.NO_CONTENT


@ns.route(SITES_EP)
class VaccinationSites(Resource):
    """
    Lists the existing vaccination sites of a county, and adds new ones.
    """
    @needs(VACCINATION_SITES, READ)
    @ns.doc(params=COUNTY_DOC)
    @ns.response(HTTPStatus.OK, 'The sites', vaccination_sites_model)
    @ns.response(HTTPStatus.BAD_REQUEST, NO_COUNTY)
    def get(self):
        """
        Returns every loaded vaccination site in a county, and your own.
        """
        return {SITES_RESP: vsqry.get_sites(county_arg(), current_account())}

    @needs(VACCINATION_SITES, CREATE)
    @ns.expect(new_vaccination_site_model)
    @ns.response(HTTPStatus.CREATED, 'The new site', vaccination_site_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the site is invalid')
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def post(self):
        """
        Adds a vaccination site and returns it with its id.
        """
        return add_site(vsqry)


@ns.route(SITES_EP + SITE_ID)
@ns.doc(params=SITE_ID_DOC)
@ns.response(HTTPStatus.NOT_FOUND, NO_SITE)
class VaccinationSite(Resource):
    """
    Gets, updates or deletes one vaccination site.
    """
    @needs(VACCINATION_SITES, READ)
    @ns.response(HTTPStatus.OK, 'The site', vaccination_site_model)
    def get(self, site_id):
        """
        Returns one vaccination site.
        """
        return get_site(vsqry, site_id)

    @needs(VACCINATION_SITES, UPDATE)
    @ns.expect(vaccination_site_changes_model)
    @ns.response(HTTPStatus.OK, 'The updated site', vaccination_site_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the change is invalid')
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    @ns.response(HTTPStatus.FORBIDDEN, LOADED)
    def put(self, site_id):
        """
        Updates a vaccination site of yours. Send only the fields to change.
        """
        return update_site(vsqry, site_id)

    @needs(VACCINATION_SITES, DELETE)
    @ns.response(HTTPStatus.NO_CONTENT, 'Deleted')
    @ns.response(HTTPStatus.FORBIDDEN, LOADED)
    def delete(self, site_id):
        """
        Deletes a vaccination site of yours.
        """
        return delete_site(vsqry, site_id)


@ns.route(CANDIDATES_EP)
class CandidateSites(Resource):
    """
    Lists the possible mobile clinic sites of a county, and adds new ones.
    """
    @needs(CANDIDATE_SITES, READ)
    @ns.doc(params=COUNTY_DOC)
    @ns.response(HTTPStatus.OK, 'The sites', candidate_sites_model)
    @ns.response(HTTPStatus.BAD_REQUEST, NO_COUNTY)
    def get(self):
        """
        Returns every loaded candidate site in a county, and your own.
        """
        return {SITES_RESP: csqry.get_sites(county_arg(), current_account())}

    @needs(CANDIDATE_SITES, CREATE)
    @ns.expect(new_candidate_site_model)
    @ns.response(HTTPStatus.CREATED, 'The new site', candidate_site_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the site is invalid')
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def post(self):
        """
        Adds a candidate site and returns it with its id.
        """
        return add_site(csqry)


@ns.route(CANDIDATES_EP + SITE_ID)
@ns.doc(params=SITE_ID_DOC)
@ns.response(HTTPStatus.NOT_FOUND, NO_SITE)
class CandidateSite(Resource):
    """
    Gets, updates or deletes one candidate site.
    """
    @needs(CANDIDATE_SITES, READ)
    @ns.response(HTTPStatus.OK, 'The site', candidate_site_model)
    def get(self, site_id):
        """
        Returns one candidate site.
        """
        return get_site(csqry, site_id)

    @needs(CANDIDATE_SITES, UPDATE)
    @ns.expect(candidate_site_changes_model)
    @ns.response(HTTPStatus.OK, 'The updated site', candidate_site_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'Why the change is invalid')
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    @ns.response(HTTPStatus.FORBIDDEN, LOADED)
    def put(self, site_id):
        """
        Updates a candidate site of yours. Send only the fields to change.
        """
        return update_site(csqry, site_id)

    @needs(CANDIDATE_SITES, DELETE)
    @ns.response(HTTPStatus.NO_CONTENT, 'Deleted')
    @ns.response(HTTPStatus.FORBIDDEN, LOADED)
    def delete(self, site_id):
        """
        Deletes a candidate site of yours.
        """
        return delete_site(csqry, site_id)
