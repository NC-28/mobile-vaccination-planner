"""
This creates our flask app. Most of its endpoints are in the *_endpoints.py
files, with a RESTX namespace in each.
The endpoint called `endpoints` will return all available endpoints.
"""
from flask import Flask
from flask_restx import Resource, Api, fields
from flask_cors import CORS

from server.area_endpoints import ns as areas_ns
from server.shared import MAX_BODY_BYTES
from server.site_endpoints import ns as sites_ns

app = Flask(__name__)
CORS(app)
app.config['MAX_CONTENT_LENGTH'] = MAX_BODY_BYTES  # 413 for anything bigger
# otherwise flask-restx adds route suggestions to our 404 messages
app.config['RESTX_ERROR_404_HELP'] = False
api = Api(app)
api.add_namespace(sites_ns)
api.add_namespace(areas_ns)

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
MESSAGE = 'Message'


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
