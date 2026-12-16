"""
What the endpoint modules share: the checks on every request body, the
county in the URL, who is asking, and what they can do.
"""
import copy
import math
from functools import wraps
from http import HTTPStatus

import werkzeug.exceptions as wz
from flask import g, request
from flask_restx import Namespace, abort

import security.accounts as accounts
from security.security import READ, is_permitted, needs_login

MAX_BODY_BYTES = 1_000_000  # a site takes about 300
MAX_LEVELS = 10  # in a body; a site with its open hours has 3

COUNTY_ARG = 'county'
NO_COUNTY = f'{COUNTY_ARG} is required'
NOT_AN_OBJECT = 'The request body must be a JSON object'
TOO_BIG = 'The request body is over 1 MB'
NOT_JSON = ('The request body must be JSON, with no NaN or Infinity, no field '
            f'name that starts with $, and at most {MAX_LEVELS} levels')

AUTHORIZATION = 'Authorization'  # the header a login is sent in
BEARER = 'Bearer'  # and what comes before it
BAD_LOGIN = 'This login has ended or is not valid. Please log in again'
NO_LOGIN = 'Please log in first'
LOADED = "This was loaded with the data, so nobody can change it"

# The login in Swagger: what its Authorize button asks for
LOGIN_DOC = 'login'
AUTHORIZATIONS = {LOGIN_DOC: {
    'type': 'apiKey', 'in': 'header', 'name': AUTHORIZATION,
    'description': f'{BEARER}, a space, and the token that /login gives'}}
docs = Namespace('shared')  # only to document what needs() does


def changes_model(ns, name, model):
    """
    The model for an edit: the fields of this one, which is for adding. None
    is required, and one that's left out stays as it is, so none has a
    default either. A field that holds an object is replaced as a whole, so
    what's required inside it still is.
    """
    changes = {}
    for field_name, field in model.items():
        changes[field_name] = copy.copy(field)
        changes[field_name].required = False
        changes[field_name].default = None
    return ns.model(name, changes)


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


def json_object():
    """
    The request body, or a 400 response if it isn't a JSON object, or a 413
    if it's too big.
    """
    try:
        body = request.get_json()
    except wz.RequestEntityTooLarge:
        abort(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    except (wz.BadRequest, RecursionError):
        abort(HTTPStatus.BAD_REQUEST, NOT_JSON)
    if not is_readable(body, MAX_LEVELS):
        abort(HTTPStatus.BAD_REQUEST, NOT_JSON)
    if not isinstance(body, dict):
        abort(HTTPStatus.BAD_REQUEST, NOT_AN_OBJECT)
    return body


def county_arg():
    """The county in the URL, or a 400 response if there's none."""
    county_fips = request.args.get(COUNTY_ARG)
    if not county_fips:
        abort(HTTPStatus.BAD_REQUEST, NO_COUNTY)
    return county_fips


def current_account():
    """
    The username of whoever sends this request, or None for a visitor. If
    they send a login that isn't valid anymore, a 401 response, whatever
    they ask for. It's looked up once for each request.
    """
    if 'account' not in g:
        g.account = _read_account()
    return g.account


def _read_account():
    header = request.headers.get(AUTHORIZATION)
    if header is None:
        return None
    kind, _, login = header.partition(' ')
    username = None
    if kind.lower() == BEARER.lower():
        username = accounts.read_login(login)
    if not username:
        abort(HTTPStatus.UNAUTHORIZED, BAD_LOGIN)
    return username


def needs(feature, action):
    """
    Decorate a method of a route that takes an action on this kind of item.
    It answers with a 401, before it reads anything else, if that takes an
    account and there's no login, or if there's one that isn't valid. Swagger
    says so too. A route for one item has to call check_item() as well.
    """
    login_needed = needs_login(feature, action)

    def decorate(method):
        @wraps(method)
        def wrapper(*args, **kwargs):
            if current_account() is None and login_needed:
                abort(HTTPStatus.UNAUTHORIZED, NO_LOGIN)
            g.needs = feature, action
            return method(*args, **kwargs)
        return docs.doc(
            security=LOGIN_DOC if login_needed else [{}, LOGIN_DOC],
            responses={HTTPStatus.UNAUTHORIZED.value: (
                f'{NO_LOGIN}, or: {BAD_LOGIN}' if login_needed
                else BAD_LOGIN)})(wrapper)
    return decorate


def check_item(item, missing):
    """
    Return an item, as it's stored, if whoever asks can do what the route
    needs(). If not, answer with a 404 that says it's missing, the same for
    one that isn't there and for someone else's. It's only a 403 if they can
    see it.
    """
    feature, action = g.needs
    if not item or not is_permitted(feature, READ, current_account(), item):
        abort(HTTPStatus.NOT_FOUND, missing)
    if not is_permitted(feature, action, current_account(), item):
        abort(HTTPStatus.FORBIDDEN, LOADED)
    return item
