"""
This creates our flask app. Most of its endpoints are in the *_endpoints.py
files, with a RESTX namespace in each.
The endpoint called `endpoints` will return all available endpoints.
"""
from http import HTTPStatus

from flask import Flask
from flask_restx import Resource, Api, fields
from flask_cors import CORS

from server.account_endpoints import ns as accounts_ns
from server.area_endpoints import ns as areas_ns
from server.campaign_endpoints import ns as campaigns_ns
from server.deployment_endpoints import ns as deployments_ns
from server.mobile_unit_endpoints import ns as mobile_units_ns
from server.shared import AUTHORIZATIONS, MAX_BODY_BYTES
from server.site_endpoints import ns as sites_ns

# How long a browser remembers that a page may send a login here. It asks
# before each request otherwise. Two hours is the most that Chrome allows.
ASK_AGAIN = 2 * 60 * 60  # seconds

app = Flask(__name__)
CORS(app, max_age=ASK_AGAIN)
app.config['MAX_CONTENT_LENGTH'] = MAX_BODY_BYTES  # 413 for anything bigger
# otherwise flask-restx adds route suggestions to our 404 messages
app.config['RESTX_ERROR_404_HELP'] = False
api = Api(app, title='Mobile Vaccination Planner API',
          description='Finds who lacks access to vaccination in New York '
                      'State, and plans where mobile clinics should go',
          authorizations=AUTHORIZATIONS)
api.add_namespace(accounts_ns)
api.add_namespace(sites_ns)
api.add_namespace(areas_ns)
api.add_namespace(campaigns_ns)
api.add_namespace(deployments_ns)
api.add_namespace(mobile_units_ns)

ENDPOINT_EP = '/endpoints'
ENDPOINT_RESP = 'Available endpoints'
HELLO_EP = '/hello'
HELLO_RESP = 'hello'
MESSAGE = 'Message'

hello_model = api.model('Hello', {HELLO_RESP: fields.String(example='world')})
endpoints_model = api.model('Endpoints', {
    ENDPOINT_RESP: fields.List(fields.String(example=HELLO_EP))})


@api.route(HELLO_EP)
class HelloWorld(Resource):
    """
    The purpose of the HelloWorld class is to have a simple test to see if the
    app is working at all.
    """
    @api.response(HTTPStatus.OK, 'The server is running', hello_model)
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
    @api.response(HTTPStatus.OK, 'The endpoints', endpoints_model)
    def get(self):
        """
        Returns a sorted list of available endpoints.
        """
        endpoints = sorted(rule.rule for rule in api.app.url_map.iter_rules())
        return {ENDPOINT_RESP: endpoints}
