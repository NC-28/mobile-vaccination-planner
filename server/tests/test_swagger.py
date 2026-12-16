"""
Tests for the docs, which Swagger builds from the app, so that a new route
can't be forgotten. Those of one kind of item are in its own test file.
"""
from http.client import NO_CONTENT, OK

import pytest

import areas.load as areas_load
import areas.query as aqry
import candidate_sites.load as csload
import candidate_sites.query as csqry
import counties.load as counties_load
import counties.query as cqry
import data.db_connect as dbc
import server.endpoints as ep
import states.load as states_load
import states.query as sqry
import vaccination_sites.load as vsload
import vaccination_sites.query as vsqry
from data.checks import DAYS, END, START
from server.area_endpoints import RADIUS_ARG, STATES_EP
from server.site_endpoints import CANDIDATES_EP, SITES_EP

TEST_CLIENT = ep.app.test_client()
SWAGGER_EP = '/swagger.json'
METHODS = ('get', 'post', 'put', 'delete')
SPEC = TEST_CLIENT.get(SWAGGER_EP).get_json()
MODELS = SPEC['definitions']
OPERATIONS = {(method, path): operation
              for path, operations in SPEC['paths'].items()
              for method, operation in operations.items()
              if method in METHODS}
EVERY_OPERATION = pytest.mark.parametrize(
    'method, path', OPERATIONS, ids=lambda part: part)
COUNTY = '36007'


def parameters(method, path):
    return [*SPEC['paths'][path].get('parameters', ()),
            *OPERATIONS[method, path].get('parameters', ())]


def model_of(schema):
    return MODELS[schema['$ref'].rpartition('/')[2]]


def body_model(method, path):
    body, = [param for param in parameters(method, path)
             if param['in'] == 'body']
    return model_of(body['schema'])


def test_the_docs_have_every_route():
    """Flask's own ones, and those that show the docs, aren't in them."""
    documented = {path.replace('{', '<').replace('}', '>')
                  for path in SPEC['paths']}
    routes = {rule.rule for rule in ep.app.url_map.iter_rules()}
    assert routes - documented == {'/', SWAGGER_EP, '/static/<path:filename>',
                                   '/swaggerui/<path:filename>'}


@EVERY_OPERATION
def test_every_answer_is_described(method, path):
    answers = {status: answer for status, answer
               in OPERATIONS[method, path]['responses'].items()
               if status.startswith('2')}
    assert answers
    for status, answer in answers.items():
        if status != str(NO_CONTENT):
            assert model_of(answer['schema'])['properties']


@EVERY_OPERATION
def test_every_parameter_is_described(method, path):
    for param in parameters(method, path):
        if param['in'] == 'body':
            assert model_of(param['schema'])['properties']
        else:
            assert param['description']
            assert param['type'] == ('number' if param['name'] == RADIUS_ARG
                                     else 'string')


@pytest.mark.parametrize('path', [path for method, path in OPERATIONS
                                  if method == 'put'])
def test_an_edit_takes_any_of_the_fields(path):
    """The ones that adding takes, but none is required or filled in."""
    edit = body_model('put', path)
    new = body_model('post', path.rpartition('/')[0])
    assert 'required' not in edit
    assert new['required']
    assert edit['properties'] == {
        name: {key: value for key, value in field.items() if key != 'default'}
        for name, field in new['properties'].items()}


@pytest.fixture(scope='module')
def some_places(read_raw):
    """The states, and a county with its areas and one site of each kind."""
    def in_county(docs):
        return [doc for doc in docs if doc[aqry.COUNTY_FIPS] == COUNTY]
    candidate, *_ = in_county(read_raw(csload.read_candidates))
    stored = {
        sqry.STATES_COLLECTION: states_load.read_states(),
        cqry.COUNTIES_COLLECTION: counties_load.read_counties(),
        aqry.AREAS_COLLECTION: in_county(areas_load.read_areas()),
        vsqry.SITES_COLLECTION: in_county(read_raw(vsload.read_sites))[:1],
        csqry.CANDIDATES_COLLECTION: [{**candidate, csqry.AVAILABILITY: {
            DAYS: ['Mon'], START: '09:00', END: '17:00'}}]}
    for collection, docs in stored.items():
        dbc.create_many(collection, [dict(doc) for doc in docs],
                        db=dbc.TEST_DB)
    yield
    for collection in stored:
        dbc.drop(collection, db=dbc.TEST_DB)


TYPES = {'object': dict, 'array': list, 'string': str, 'boolean': bool,
         'integer': int, 'number': (int, float)}


def check_shape(value, schema):
    """
    That a value is of the type its model says and has no field the model
    doesn't, and the same for everything in it.
    """
    if 'allOf' in schema:  # a model, with a description of this use of it
        schema, = schema['allOf']
    if '$ref' in schema:
        schema = model_of(schema)
    assert isinstance(value, TYPES[schema['type']])
    if isinstance(value, dict):
        fields = schema.get('properties', {})
        for name, item in value.items():
            check_shape(item, fields.get(name)
                        or schema['additionalProperties'])
    elif isinstance(value, list):
        for item in value:
            check_shape(item, schema['items'])


@pytest.mark.parametrize('path, query', [
    ('/hello', ''), ('/endpoints', ''), (STATES_EP, ''),
    (SITES_EP, f'?county={COUNTY}'), (CANDIDATES_EP, f'?county={COUNTY}')])
def test_an_answer_looks_like_its_model(
        path, query, some_places, endpoints_use_test_db):
    resp = TEST_CLIENT.get(path + query)
    assert resp.status_code == OK
    answer, = resp.get_json().values()
    assert answer
    check_shape(resp.get_json(),
                OPERATIONS['get', path]['responses'][str(OK)]['schema'])
