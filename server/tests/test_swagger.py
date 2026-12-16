"""
Tests for the docs, which Swagger builds from the app, so that a new route
can't be forgotten. Those of one kind of item are in its own test file.
"""
import pytest

import server.endpoints as ep

TEST_CLIENT = ep.app.test_client()
SWAGGER_EP = '/swagger.json'
METHODS = ('get', 'post', 'put', 'delete')
SPEC = TEST_CLIENT.get(SWAGGER_EP).get_json()
MODELS = SPEC['definitions']
OPERATIONS = {(method, path): operation
              for path, operations in SPEC['paths'].items()
              for method, operation in operations.items()
              if method in METHODS}


def parameters(method, path):
    return [*SPEC['paths'][path].get('parameters', ()),
            *OPERATIONS[method, path].get('parameters', ())]


def model_of(schema):
    return MODELS[schema['$ref'].rpartition('/')[2]]


def body_model(method, path):
    body, = [param for param in parameters(method, path)
             if param['in'] == 'body']
    return model_of(body['schema'])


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
