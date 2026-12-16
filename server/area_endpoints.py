"""
The endpoints about places: states, counties, and which areas have access to
vaccination.
"""
import math
from http import HTTPStatus

from flask import request
from flask_restx import Namespace, Resource, abort, fields

import areas.query as aqry
import candidate_sites.query as csqry
import counties.query as cqry
import data.db_connect as dbc
import states.query as sqry
import vaccination_sites.query as vsqry
from access.baseline import (area_access, area_has_access, nearest_provider,
                             underserved_areas)
from access.coverage import candidate_coverage
from access.validation import DEFAULT_RADIUS_KM
from geo.distance import MAX_DISTANCE_KM
from security.security import CANDIDATE_SITES, READ, VACCINATION_SITES
from server.shared import (COUNTY_ARG, NO_COUNTY, county_arg,
                           current_account, needs)
from server.site_endpoints import (CANDIDATES_EP, NO_SITE, SITE_ID,
                                   SITE_ID_DOC, get_site, point_model)

STATES_EP = '/states'
STATE_RESP = 'States:'
STATE_CODE = 'code'
STATE_CODE_DOC = 'Two-letter state code, e.g. NY'
COUNTIES_EP = f'{STATES_EP}/<{STATE_CODE}>/counties'
NO_STATE = 'No state has this code'
COVERAGE = '/coverage'
AREA_ID = 'area_id'
AREA_ID_DOC = 'Census tract GEOID, e.g. 36007000100'
AREAS_EP = '/areas'
AREA_EP = f'{AREAS_EP}/<{AREA_ID}>'
HAS_ACCESS = 'has_access'
ACCESS = '/access'
NEAREST_PROVIDER = '/nearest-provider'
NO_AREA = 'No area has this id'
NO_PROVIDER = 'No vaccination site is active'
UNDERSERVED_EP = f'{ACCESS}/underserved'
NO_AREAS = 'No areas are loaded for this county'
RADIUS_ARG = 'radius'
RADIUS_DOC = {
    'description': f'Service radius in km, {DEFAULT_RADIUS_KM} by default',
    'type': 'number'}
BAD_RADIUS = (f'{RADIUS_ARG} must be a number above 0, up to '
              f'{MAX_DISTANCE_KM:.0f}')
COUNTY_AND_RADIUS_DOC = {
    COUNTY_ARG: {'description': 'County FIPS code, e.g. 36007',
                 'required': True},
    RADIUS_ARG: RADIUS_DOC}

ns = Namespace('areas', description='States, counties and access', path='/')

state_model = ns.model('State', {
    sqry.CODE: fields.String(description="Two-letter state code"),
    'name': fields.String,
    sqry.FIPS: fields.String(description="State FIPS code"),
    dbc.LOCATION: fields.Nested(point_model),
})

states_model = ns.model('States', {
    STATE_RESP: fields.Wildcard(
        fields.Nested(state_model), description="Each state, by its code"),
})

county_model = ns.model('County', {
    cqry.FIPS: fields.String(description="County FIPS code"),
    cqry.NAME: fields.String,
    cqry.STATE_FIPS: fields.String(description="State FIPS code"),
    cqry.POPULATION: fields.Integer(description="Residents, 2020 Census"),
    dbc.LOCATION: fields.Nested(
        point_model, description="Center of population"),
})

COUNTIES_RESP = 'Counties'
counties_model = ns.model('Counties', {
    COUNTIES_RESP: fields.List(fields.Nested(county_model)),
})

# What the access package's reports hold
area_access_model = ns.model('AreaAccess', {
    'area_id': fields.String,
    HAS_ACCESS: fields.Boolean(
        description="Whether an active vaccination site is in range"),
    'providers_in_range': fields.List(
        fields.String, description="Vaccination site ids, nearest first"),
    'radius_km': fields.Float,
})

nearest_provider_model = ns.model('NearestProvider', {
    'provider_id': fields.String(description="Vaccination site id"),
    'distance_km': fields.Float,
})

access_area_model = ns.model('AccessArea', {
    aqry.ID: fields.String(description="Census tract GEOID"),
    aqry.POPULATION: fields.Integer(description="People to reach"),
    dbc.LOCATION: fields.Nested(point_model),
})

AREAS_RESP = 'Areas'
underserved_model = ns.model('UnderservedAreas', {
    AREAS_RESP: fields.List(fields.Nested(access_area_model)),
})

area_with_access_model = ns.clone('AreaWithAccess', access_area_model, {
    HAS_ACCESS: area_access_model[HAS_ACCESS],
})

areas_model = ns.model('Areas', {
    AREAS_RESP: fields.List(fields.Nested(area_with_access_model)),
})

candidate_coverage_model = ns.model('CandidateCoverage', {
    'candidate_id': fields.String(description="Candidate site id"),
    'area_ids': fields.List(
        fields.String, description="Underserved areas in range"),
    'reachable_population': fields.Integer(
        description="People in those areas"),
})


# The steps the access endpoints share.

def radius_arg():
    """The radius in the URL, in km, or a 400 response if it's invalid."""
    try:
        radius_km = float(request.args.get(RADIUS_ARG, DEFAULT_RADIUS_KM))
    except ValueError:
        radius_km = math.nan
    if not 0 < radius_km <= MAX_DISTANCE_KM:
        abort(HTTPStatus.BAD_REQUEST, BAD_RADIUS)
    return radius_km


def get_area(area_id):
    area = aqry.get_access_area(area_id)
    if not area:
        abort(HTTPStatus.NOT_FOUND, NO_AREA)
    return area


def county_and_radius():
    """The county and the radius in the URL, or a 400 response."""
    return county_arg(), radius_arg()


def areas_and_providers(county_fips, radius_km):
    """
    The county's areas, and the vaccination sites that could be in range of
    one: the loaded ones, and those of whoever asks. Or a 404 response if it
    has no areas: an empty list of underserved ones would mean all have
    access.
    """
    areas = aqry.get_access_areas(county_fips)
    if not areas:
        abort(HTTPStatus.NOT_FOUND, NO_AREAS)
    return areas, vsqry.get_access_providers(county_fips, radius_km,
                                             current_account())


def underserved_in(county_fips, radius_km):
    """The county's areas with no active vaccination site in range."""
    areas, providers = areas_and_providers(county_fips, radius_km)
    return underserved_areas(areas, providers, radius_km)


@ns.route(STATES_EP)
class States(Resource):
    """
    The get method will return a list of all states in the database.
    """
    @ns.response(HTTPStatus.OK, 'The states', states_model)
    def get(self):
        """
        Returns every state, by its two-letter code.
        """
        states = sqry.get_states()
        return {STATE_RESP: states}


@ns.route(COUNTIES_EP)
@ns.doc(params={STATE_CODE: STATE_CODE_DOC})
class Counties(Resource):
    """
    The counties in a state.
    """
    @ns.response(HTTPStatus.OK, 'The counties', counties_model)
    @ns.response(HTTPStatus.NOT_FOUND, NO_STATE)
    def get(self, code):
        """
        Returns every county in a state.
        """
        state = sqry.get_states().get(code)
        if not state:
            abort(HTTPStatus.NOT_FOUND, NO_STATE)
        return {COUNTIES_RESP: cqry.get_counties(state[sqry.FIPS])}


@ns.route(CANDIDATES_EP + SITE_ID + COVERAGE)
@ns.doc(params=SITE_ID_DOC)
class CandidateCoverage(Resource):
    """
    The underserved people a candidate site would reach.
    """
    @needs(CANDIDATE_SITES, READ)
    @ns.doc(params={RADIUS_ARG: RADIUS_DOC})
    @ns.response(HTTPStatus.OK, 'The coverage report',
                 candidate_coverage_model)
    @ns.response(HTTPStatus.BAD_REQUEST, BAD_RADIUS)
    @ns.response(HTTPStatus.NOT_FOUND, f'{NO_SITE}, or {NO_AREAS}')
    def get(self, site_id):
        """
        Returns the underserved areas of its county that a site would reach.
        """
        radius_km = radius_arg()
        site = get_site(csqry, site_id)
        areas = underserved_in(site[csqry.COUNTY_FIPS], radius_km)
        return candidate_coverage(site, areas, radius_km)


@ns.route(AREAS_EP)
class Areas(Resource):
    """
    The areas of a county.
    """
    @needs(VACCINATION_SITES, READ)
    @ns.doc(params=COUNTY_AND_RADIUS_DOC)
    @ns.response(HTTPStatus.OK, 'The areas', areas_model)
    @ns.response(HTTPStatus.BAD_REQUEST, f'{NO_COUNTY}, or {BAD_RADIUS}')
    @ns.response(HTTPStatus.NOT_FOUND, NO_AREAS)
    def get(self):
        """
        Returns every area of a county, and whether it has access.
        """
        county_fips, radius_km = county_and_radius()
        areas, providers = areas_and_providers(county_fips, radius_km)
        return {AREAS_RESP: [
            {**area, HAS_ACCESS: area_has_access(area, providers, radius_km)}
            for area in areas]}


@ns.route(AREA_EP + ACCESS)
@ns.doc(params={AREA_ID: AREA_ID_DOC})
class AreaAccess(Resource):
    """
    Whether an area has access to vaccination.
    """
    @needs(VACCINATION_SITES, READ)
    @ns.doc(params={RADIUS_ARG: RADIUS_DOC})
    @ns.response(HTTPStatus.OK, 'The access report', area_access_model)
    @ns.response(HTTPStatus.BAD_REQUEST, BAD_RADIUS)
    @ns.response(HTTPStatus.NOT_FOUND, NO_AREA)
    def get(self, area_id):
        """
        Returns whether an area has access, and to which sites.
        """
        radius_km = radius_arg()
        area = get_area(area_id)
        providers = vsqry.get_providers_within(
            area[dbc.LOCATION], radius_km, current_account())
        return area_access(area, providers, radius_km)


@ns.route(AREA_EP + NEAREST_PROVIDER)
@ns.doc(params={AREA_ID: AREA_ID_DOC})
class NearestProvider(Resource):
    """
    The vaccination site nearest an area.
    """
    @needs(VACCINATION_SITES, READ)
    @ns.response(HTTPStatus.OK, 'The nearest active site',
                 nearest_provider_model)
    @ns.response(HTTPStatus.NOT_FOUND, f'{NO_AREA}, or {NO_PROVIDER}')
    def get(self, area_id):
        """
        Returns the active vaccination site nearest an area, at any distance.
        """
        area = get_area(area_id)
        provider = vsqry.get_nearest_provider(area[dbc.LOCATION],
                                              current_account())
        if not provider:
            abort(HTTPStatus.NOT_FOUND, NO_PROVIDER)
        return nearest_provider(area, [provider])


@ns.route(UNDERSERVED_EP)
class UnderservedAreas(Resource):
    """
    The areas of a county that have no access to vaccination.
    """
    @needs(VACCINATION_SITES, READ)
    @ns.doc(params=COUNTY_AND_RADIUS_DOC)
    @ns.response(HTTPStatus.OK, 'The underserved areas', underserved_model)
    @ns.response(HTTPStatus.BAD_REQUEST, f'{NO_COUNTY}, or {BAD_RADIUS}')
    @ns.response(HTTPStatus.NOT_FOUND, NO_AREAS)
    def get(self):
        """
        Returns a county's underserved areas, biggest population first.
        """
        areas = underserved_in(*county_and_radius())
        return {AREAS_RESP: sorted(
            areas, key=lambda area: (-area[aqry.POPULATION], area[aqry.ID]))}
