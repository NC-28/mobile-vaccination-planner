"""
What the endpoint modules share: the checks on every request body, the
county in the URL, and who is asking.
"""
import math
from http import HTTPStatus

import werkzeug.exceptions as wz
from flask import request
from flask_restx import abort

import security.accounts as accounts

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
    they ask for.
    """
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
