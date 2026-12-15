"""
This is the file containing all of the endpoints for our flask app.
The endpoint called `endpoints` will return all available endpoints.
"""
import math
from http import HTTPStatus

from flask import Flask, request
from flask_restx import Resource, Api, fields  # Namespace
from flask_cors import CORS

import werkzeug.exceptions as wz

import areas.query as aqry
import candidate_sites.query as csqry
import counties.query as cqry
import data.db_connect as dbc
import states.query as sqry
import vaccination_sites.query as vsqry
from access.baseline import area_access, nearest_provider, underserved_areas
from access.coverage import candidate_coverage
from geo.distance import MAX_DISTANCE_KM
from geo.points import POINT

MAX_BODY_BYTES = 1_000_000  # a site takes about 300
MAX_LEVELS = 10  # in a body; a site with its open hours has 3

app = Flask(__name__)
CORS(app)
app.config['MAX_CONTENT_LENGTH'] = MAX_BODY_BYTES  # 413 for anything bigger
# otherwise flask-restx adds route suggestions to our 404 messages
app.config['RESTX_ERROR_404_HELP'] = False
api = Api(app)

campaign_model = api.model('Campaign', {
    'available_doses': fields.Integer
    (required=True, description="Available vaccine doses"),
    'mobile_units': fields.Integer
    (required=True, description="Number of mobile units"),
    'max_sites': fields.Integer
    (required=True, description="Maximum deployment sites"),
    'radius': fields.Float
    (required=True, description="Service radius"),
    'objective': fields.String
    (required=True, description="Optimization objective"),
})

mobile_unit_model = api.model('MobileUnit', {
    'name': fields.String(
        required=True, description="Mobile unit name"),
    "dose_capacity": fields.Integer(
        required=True, description="Maximum vaccine doses"),
    'active': fields.Boolean(
        required=True, description="Whether unit is active"),
    'operating_window': fields.String(
        required=True, description="Operating schedule"),
})

point_model = api.model('Point', {
    'type': fields.String(required=True, enum=[POINT]),
    'coordinates': fields.List(
        fields.Float, required=True, min_items=2, max_items=2,
        description="[longitude, latitude]"),
})

# What a site takes. These only document the fields: query.py checks them.
SITE_FIELDS = {  # the ones both site types have
    vsqry.NAME: fields.String(required=True, description="Site name"),
    vsqry.ADDRESS: fields.String(
        required=True, description="Street address, or blank if unknown"),
    vsqry.STATE_FIPS: fields.String(
        required=True, description="State FIPS code", example='36'),
    vsqry.COUNTY_FIPS: fields.String(
        required=True, description="County FIPS code", example='36007'),
    dbc.LOCATION: fields.Nested(point_model, required=True),
    vsqry.CAPACITY: fields.Integer(
        required=True, min=0, description="Vaccine doses"),
}

new_vaccination_site_model = api.model('NewVaccinationSite', {
    **SITE_FIELDS,
    vsqry.ACTIVE: fields.Boolean(
        required=True, description="Whether the site is open"),
})

vaccination_site_model = api.clone(
    'VaccinationSite', new_vaccination_site_model,
    {vsqry.ID: fields.String(description="Site id")})

new_candidate_site_model = api.model('NewCandidateSite', {
    **SITE_FIELDS,
    csqry.SITE_TYPE: fields.String(required=True, enum=csqry.SITE_TYPES),
    csqry.AVAILABILITY: fields.Raw(
        description="Days and hours the site can host a clinic",
        example={'days': ['Mon', 'Wed', 'Sat'],
                 'start': '09:00', 'end': '17:00'}),
})

candidate_site_model = api.clone(
    'CandidateSite', new_candidate_site_model,
    {csqry.ID: fields.String(description="Site id")})

county_model = api.model('County', {
    cqry.FIPS: fields.String(description="County FIPS code"),
    cqry.NAME: fields.String,
    cqry.STATE_FIPS: fields.String(description="State FIPS code"),
    cqry.POPULATION: fields.Integer(description="Residents, 2020 Census"),
    dbc.LOCATION: fields.Nested(
        point_model, description="Center of population"),
})

COUNTIES_RESP = 'Counties'
counties_model = api.model('Counties', {
    COUNTIES_RESP: fields.List(fields.Nested(county_model)),
})

# What the access package's reports hold
area_access_model = api.model('AreaAccess', {
    'area_id': fields.String,
    'has_access': fields.Boolean(
        description="Whether an active vaccination site is in range"),
    'providers_in_range': fields.List(
        fields.String, description="Vaccination site ids, nearest first"),
    'radius_km': fields.Float,
})

nearest_provider_model = api.model('NearestProvider', {
    'provider_id': fields.String(description="Vaccination site id"),
    'distance_km': fields.Float,
})

access_area_model = api.model('AccessArea', {
    aqry.ID: fields.String(description="Census tract GEOID"),
    aqry.POPULATION: fields.Integer(description="People to reach"),
    dbc.LOCATION: fields.Nested(point_model),
})

AREAS_RESP = 'Areas'
underserved_model = api.model('UnderservedAreas', {
    AREAS_RESP: fields.List(fields.Nested(access_area_model)),
})

candidate_coverage_model = api.model('CandidateCoverage', {
    'candidate_id': fields.String(description="Candidate site id"),
    'area_ids': fields.List(
        fields.String, description="Underserved areas in range"),
    'reachable_population': fields.Integer(
        description="People in those areas"),
})


def validate_campaign(data):
    for field in ("available_doses", "mobile_units", "max_sites"):
        if data.get(field, 0) < 0:
            return f'{field} cannot be negative'
    if data.get("radius", 0) <= 0:
        return "radius must be positive"
    return None


def validate_mobile_unit(data):
    if not data.get("name"):
        return "Mobile unit name is required"
    if data.get("dose_capacity", 0) <= 0:
        return "Dose capacity must be positive"
    if not data.get("operating_window"):
        return "Operating window is required"
    return None


ENDPOINT_EP = '/endpoints'
ENDPOINT_RESP = 'Available endpoints'
HELLO_EP = '/hello'
HELLO_RESP = 'hello'
STATES_EP = '/states'
STATE_RESP = 'States:'
STATE_CODE = 'code'
STATE_CODE_DOC = 'Two-letter state code, e.g. NY'
COUNTIES_EP = f'{STATES_EP}/<{STATE_CODE}>/counties'
NO_STATE = 'No state has this code'
SITES_EP = '/vaccination-sites'
CANDIDATES_EP = '/candidate-sites'
SITES_RESP = 'Sites'
COUNTY_ARG = 'county'
SITE_ID = '/<site_id>'
COVERAGE = '/coverage'
NO_SITE = 'No site has this id'
NOT_AN_OBJECT = 'The request body must be a JSON object'
TOO_BIG = 'The request body is over 1 MB'
NOT_JSON = ('The request body must be JSON, with no NaN or Infinity, no field '
            f'name that starts with $, and at most {MAX_LEVELS} levels')
AREA_ID = 'area_id'
AREA_ID_DOC = 'Census tract GEOID, e.g. 36007000100'
AREA_EP = f'/areas/<{AREA_ID}>'
ACCESS = '/access'
NEAREST_PROVIDER = '/nearest-provider'
NO_AREA = 'No area has this id'
NO_PROVIDER = 'No vaccination site is active'
UNDERSERVED_EP = f'{ACCESS}/underserved'
NO_COUNTY = f'{COUNTY_ARG} is required'
NO_AREAS = 'No areas are loaded for this county'
RADIUS_ARG = 'radius'
DEFAULT_RADIUS_KM = 5
RADIUS_DOC = f'Service radius in km, {DEFAULT_RADIUS_KM} by default'
BAD_RADIUS = (f'{RADIUS_ARG} must be a number above 0, up to '
              f'{MAX_DISTANCE_KM:.0f}')
MESSAGE = 'Message'


def is_readable(value, levels):
    """
    Whether a value can be read back once it's stored: nested at most this
    many levels, with no NaN or Infinity, which Python reads but browsers
    don't, and no name that starts with $, which MongoDB's driver can turn
    into an object that isn't JSON.
    """
    if isinstance(value, dict):
        return levels > 0 and all(
            not name.startswith('$') and is_readable(item, levels - 1)
            for name, item in value.items())
    if isinstance(value, list):
        return levels > 0 and all(is_readable(item, levels - 1)
                                  for item in value)
    return not isinstance(value, float) or math.isfinite(value)


# The site endpoints' shared steps. qry is the site type's query module.

def json_object():
    """The request body, or a 400 response if it isn't a JSON object."""
    try:
        body = request.get_json()
    except (wz.BadRequest, RecursionError):
        api.abort(HTTPStatus.BAD_REQUEST, NOT_JSON)
    if not is_readable(body, MAX_LEVELS):
        api.abort(HTTPStatus.BAD_REQUEST, NOT_JSON)
    if not isinstance(body, dict):
        api.abort(HTTPStatus.BAD_REQUEST, NOT_AN_OBJECT)
    return body


def get_site(qry, site_id):
    site = qry.get_site(site_id)
    if not site:
        api.abort(HTTPStatus.NOT_FOUND, NO_SITE)
    return site


def add_site(qry):
    site = json_object()
    try:
        site_id = qry.add_site(site)
    except ValueError as err:
        api.abort(HTTPStatus.BAD_REQUEST, str(err))
    return get_site(qry, site_id), HTTPStatus.CREATED


def update_site(qry, site_id):
    changes = json_object()
    try:
        qry.update_site(site_id, changes)
    except ValueError as err:
        api.abort(HTTPStatus.BAD_REQUEST, str(err))
    return get_site(qry, site_id)  # 404 if there was no site to update


def delete_site(qry, site_id):
    if not qry.delete_site(site_id):
        api.abort(HTTPStatus.NOT_FOUND, NO_SITE)
    return '', HTTPStatus.NO_CONTENT


# The access endpoints' shared steps.

def radius_arg():
    """The radius in the URL, in km, or a 400 response if it's invalid."""
    try:
        radius_km = float(request.args.get(RADIUS_ARG, DEFAULT_RADIUS_KM))
    except ValueError:
        radius_km = math.nan
    if not 0 < radius_km <= MAX_DISTANCE_KM:
        api.abort(HTTPStatus.BAD_REQUEST, BAD_RADIUS)
    return radius_km


def get_area(area_id):
    area = aqry.get_access_area(area_id)
    if not area:
        api.abort(HTTPStatus.NOT_FOUND, NO_AREA)
    return area


def underserved_in(county_fips, radius_km):
    """
    The county's areas with no active vaccination site in range, or a 404
    response if it has no areas: an empty list would mean all have access.
    """
    areas = aqry.get_access_areas(county_fips)
    if not areas:
        api.abort(HTTPStatus.NOT_FOUND, NO_AREAS)
    providers = vsqry.get_access_providers(county_fips, radius_km)
    return underserved_areas(areas, providers, radius_km)


@api.route(HELLO_EP)
class HelloWorld(Resource):
    """
    The purpose of the HelloWorld class is to have a simple test to see if the
    app is working at all.
    """
    def get(self):
        """
        A trivial endpoint to see if the server is running.
        """
        return {HELLO_RESP: 'world'}


@api.route(ENDPOINT_EP)
class Endpoints(Resource):
    """
    This class will serve as live, fetchable documentation of what endpoints
    are available in the system.
    """
    def get(self):
        """
        The `get()` method will return a sorted list of available endpoints.
        """
        endpoints = sorted(rule.rule for rule in api.app.url_map.iter_rules())
        return {ENDPOINT_RESP: endpoints}


@api.route(STATES_EP)
class States(Resource):
    """
    The get method will return a list of all states in the database.
    """
    def get(self):
        """
        The get method will return a list of all states in the database.
        """
        states = sqry.get_states()
        return {STATE_RESP: states}


@api.route(COUNTIES_EP)
@api.doc(params={STATE_CODE: STATE_CODE_DOC})
class Counties(Resource):
    """
    The counties in a state.
    """
    @api.response(HTTPStatus.OK, 'The counties', counties_model)
    @api.response(HTTPStatus.NOT_FOUND, NO_STATE)
    def get(self, code):
        """
        Returns every county in a state.
        """
        state = sqry.get_states().get(code)
        if not state:
            api.abort(HTTPStatus.NOT_FOUND, NO_STATE)
        return {COUNTIES_RESP: cqry.get_counties(state[sqry.FIPS])}


@api.route(SITES_EP)
class VaccinationSites(Resource):
    """
    Lists the existing vaccination sites, and adds new ones.
    """
    @api.doc(params={COUNTY_ARG: 'County FIPS code, e.g. 36061'})
    def get(self):
        """
        Returns every vaccination site, or only those in one county.
        """
        sites = vsqry.get_sites(request.args.get(COUNTY_ARG))
        return {SITES_RESP: sites}

    @api.expect(new_vaccination_site_model)
    @api.response(HTTPStatus.CREATED, 'The new site', vaccination_site_model)
    @api.response(HTTPStatus.BAD_REQUEST, 'Why the site is invalid')
    @api.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def post(self):
        """
        Adds a vaccination site and returns it with its id.
        """
        return add_site(vsqry)


@api.route(SITES_EP + SITE_ID)
@api.response(HTTPStatus.NOT_FOUND, NO_SITE)
class VaccinationSite(Resource):
    """
    Gets, updates or deletes one vaccination site.
    """
    @api.response(HTTPStatus.OK, 'The site', vaccination_site_model)
    def get(self, site_id):
        """
        Returns one vaccination site.
        """
        return get_site(vsqry, site_id)

    @api.expect(new_vaccination_site_model)
    @api.response(HTTPStatus.OK, 'The updated site', vaccination_site_model)
    @api.response(HTTPStatus.BAD_REQUEST, 'Why the change is invalid')
    @api.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def put(self, site_id):
        """
        Updates a vaccination site. Send only the fields to change.
        """
        return update_site(vsqry, site_id)

    @api.response(HTTPStatus.NO_CONTENT, 'Deleted')
    def delete(self, site_id):
        """
        Deletes a vaccination site.
        """
        return delete_site(vsqry, site_id)


@api.route(CANDIDATES_EP)
class CandidateSites(Resource):
    """
    Lists the possible mobile clinic sites, and adds new ones.
    """
    @api.doc(params={COUNTY_ARG: 'County FIPS code, e.g. 36061'})
    def get(self):
        """
        Returns every candidate site, or only those in one county.
        """
        sites = csqry.get_sites(request.args.get(COUNTY_ARG))
        return {SITES_RESP: sites}

    @api.expect(new_candidate_site_model)
    @api.response(HTTPStatus.CREATED, 'The new site', candidate_site_model)
    @api.response(HTTPStatus.BAD_REQUEST, 'Why the site is invalid')
    @api.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def post(self):
        """
        Adds a candidate site and returns it with its id.
        """
        return add_site(csqry)


@api.route(CANDIDATES_EP + SITE_ID)
@api.response(HTTPStatus.NOT_FOUND, NO_SITE)
class CandidateSite(Resource):
    """
    Gets, updates or deletes one candidate site.
    """
    @api.response(HTTPStatus.OK, 'The site', candidate_site_model)
    def get(self, site_id):
        """
        Returns one candidate site.
        """
        return get_site(csqry, site_id)

    @api.expect(new_candidate_site_model)
    @api.response(HTTPStatus.OK, 'The updated site', candidate_site_model)
    @api.response(HTTPStatus.BAD_REQUEST, 'Why the change is invalid')
    @api.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    def put(self, site_id):
        """
        Updates a candidate site. Send only the fields to change.
        """
        return update_site(csqry, site_id)

    @api.response(HTTPStatus.NO_CONTENT, 'Deleted')
    def delete(self, site_id):
        """
        Deletes a candidate site.
        """
        return delete_site(csqry, site_id)


@api.route(CANDIDATES_EP + SITE_ID + COVERAGE)
class CandidateCoverage(Resource):
    """
    The underserved people a candidate site would reach.
    """
    @api.doc(params={RADIUS_ARG: RADIUS_DOC})
    @api.response(HTTPStatus.OK, 'The coverage report',
                  candidate_coverage_model)
    @api.response(HTTPStatus.BAD_REQUEST, BAD_RADIUS)
    @api.response(HTTPStatus.NOT_FOUND, NO_SITE)
    def get(self, site_id):
        """
        Returns the underserved areas of its county that a site would reach.
        """
        radius_km = radius_arg()
        site = get_site(csqry, site_id)
        areas = underserved_in(site[csqry.COUNTY_FIPS], radius_km)
        return candidate_coverage(site, areas, radius_km)


@api.route(AREA_EP + ACCESS)
@api.doc(params={AREA_ID: AREA_ID_DOC})
class AreaAccess(Resource):
    """
    Whether an area has access to vaccination.
    """
    @api.doc(params={RADIUS_ARG: RADIUS_DOC})
    @api.response(HTTPStatus.OK, 'The access report', area_access_model)
    @api.response(HTTPStatus.BAD_REQUEST, BAD_RADIUS)
    @api.response(HTTPStatus.NOT_FOUND, NO_AREA)
    def get(self, area_id):
        """
        Returns whether an area has access, and to which sites.
        """
        radius_km = radius_arg()
        area = get_area(area_id)
        providers = vsqry.get_providers_within(area[dbc.LOCATION], radius_km)
        return area_access(area, providers, radius_km)


@api.route(AREA_EP + NEAREST_PROVIDER)
@api.doc(params={AREA_ID: AREA_ID_DOC})
class NearestProvider(Resource):
    """
    The vaccination site nearest an area.
    """
    @api.response(HTTPStatus.OK, 'The nearest active site',
                  nearest_provider_model)
    @api.response(HTTPStatus.NOT_FOUND, f'{NO_AREA}, or {NO_PROVIDER}')
    def get(self, area_id):
        """
        Returns the active vaccination site nearest an area, at any distance.
        """
        area = get_area(area_id)
        provider = vsqry.get_nearest_provider(area[dbc.LOCATION])
        if not provider:
            api.abort(HTTPStatus.NOT_FOUND, NO_PROVIDER)
        return nearest_provider(area, [provider])


@api.route(UNDERSERVED_EP)
class UnderservedAreas(Resource):
    """
    The areas of a county that have no access to vaccination.
    """
    @api.doc(params={
        COUNTY_ARG: {'description': 'County FIPS code, e.g. 36007',
                     'required': True},
        RADIUS_ARG: RADIUS_DOC})
    @api.response(HTTPStatus.OK, 'The underserved areas', underserved_model)
    @api.response(HTTPStatus.BAD_REQUEST, f'{NO_COUNTY}, or {BAD_RADIUS}')
    @api.response(HTTPStatus.NOT_FOUND, NO_AREAS)
    def get(self):
        """
        Returns a county's underserved areas, biggest population first.
        """
        county_fips = request.args.get(COUNTY_ARG)
        if not county_fips:
            api.abort(HTTPStatus.BAD_REQUEST, NO_COUNTY)
        areas = underserved_in(county_fips, radius_arg())
        return {AREAS_RESP: sorted(
            areas, key=lambda area: (-area[aqry.POPULATION], area[aqry.ID]))}
