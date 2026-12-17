"""
The endpoints to sign up and to log in.
"""
from http import HTTPStatus

from flask_restx import Namespace, Resource, abort, fields

import security.accounts as accounts
import security.captcha as captcha
from data.checks import check_fields
from server.shared import TOO_BIG, json_object

SIGNUP_EP = '/signup'
LOGIN_EP = '/login'
CAPTCHA_TOKEN = 'captcha_token'
LOGIN_FIELDS = (accounts.USERNAME, accounts.PASSWORD)
SIGNUP_FIELDS = (*LOGIN_FIELDS, CAPTCHA_TOKEN)

ns = Namespace('accounts', description='Signing up and logging in', path='/')

login_model = ns.model('Login', {
    accounts.USERNAME: fields.String(
        required=True, example='planner',
        description="3 to 30 letters, digits, dots, dashes and underscores. "
                    "Capitals count as small letters"),
    accounts.PASSWORD: fields.String(
        required=True, format='password', min_length=accounts.MIN_PASSWORD,
        max_length=accounts.MAX_PASSWORD),
})

signup_model = ns.clone('SignUp', login_model, {
    CAPTCHA_TOKEN: fields.String(
        required=True, max_length=captcha.MAX_PROOF,
        description="What Cloudflare Turnstile gives a person. It works once, "
                    "for five minutes"),
})

logged_in_model = ns.model('LoggedIn', {
    accounts.USERNAME: fields.String(description="In small letters"),
    accounts.TOKEN: fields.String(
        description="Send it with each request, as Authorization: Bearer "
                    "<token>. It works for 7 days"),
})


@ns.route(SIGNUP_EP)
class SignUp(Resource):
    """
    Makes an account.
    """
    @ns.expect(signup_model)
    @ns.response(HTTPStatus.CREATED, 'The new account', logged_in_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'What is wrong with it')
    @ns.response(HTTPStatus.CONFLICT, accounts.TAKEN)
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    @ns.response(HTTPStatus.SERVICE_UNAVAILABLE, captcha.UNAVAILABLE)
    def post(self):
        """
        Makes an account and logs in. Nobody can reset its password.
        """
        body = json_object()
        try:
            check_fields(body, SIGNUP_FIELDS, ())
            account = accounts.sign_up(body[accounts.USERNAME],
                                       body[accounts.PASSWORD],
                                       body[CAPTCHA_TOKEN])
        except ValueError as err:
            abort(HTTPStatus.BAD_REQUEST, str(err))
        except accounts.TakenError as err:
            abort(HTTPStatus.CONFLICT, str(err))
        except captcha.UnavailableError as err:
            abort(HTTPStatus.SERVICE_UNAVAILABLE, str(err))
        return account, HTTPStatus.CREATED


@ns.route(LOGIN_EP)
class LogIn(Resource):
    """
    Logs in to an account.
    """
    @ns.expect(login_model)
    @ns.response(HTTPStatus.OK, 'The account', logged_in_model)
    @ns.response(HTTPStatus.BAD_REQUEST, 'What is wrong with it')
    @ns.response(HTTPStatus.UNAUTHORIZED, accounts.WRONG)
    @ns.response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, TOO_BIG)
    @ns.response(HTTPStatus.TOO_MANY_REQUESTS, accounts.LOCKED)
    def post(self):
        """
        Logs in. After 10 wrong passwords, the account takes no logins for 15
        minutes.
        """
        body = json_object()
        try:
            check_fields(body, LOGIN_FIELDS, ())
            return accounts.log_in(body[accounts.USERNAME],
                                   body[accounts.PASSWORD])
        except ValueError as err:
            abort(HTTPStatus.BAD_REQUEST, str(err))
        except accounts.WrongPasswordError as err:
            abort(HTTPStatus.UNAUTHORIZED, str(err))
        except accounts.LockedError as err:
            abort(HTTPStatus.TOO_MANY_REQUESTS, str(err))
