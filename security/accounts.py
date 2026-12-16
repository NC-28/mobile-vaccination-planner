"""
Accounts: signing up, logging in, and the signed logins that say who is asking.

An account's id is its username in small letters, so no two people can have
the same one. Its password is only stored as a hash. The server stores no
logins: each is signed with a key that the app makes itself, and is good for
LOGIN_SECONDS, as long as the account isn't deleted.
"""
import hashlib
import re
import secrets
import time

from itsdangerous import BadData, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

import data.db_connect as dbc
import security.captcha as captcha

ACCOUNTS_COLLECTION = 'accounts'
USERNAME = 'username'
PASSWORD = 'password'
TOKEN = 'token'  # a signed login, to send with each request
PASSWORD_HASH = 'password_hash'
WRONG_PASSWORDS = 'wrong_passwords'  # in a row, so far
LOCKED_UNTIL = 'locked_until'  # in seconds since 1970, like time.time()

# The signing key is the only one in its collection
SECRETS_COLLECTION = 'secrets'
SIGNING_KEY = 'signing_key'
KEY = 'key'
KEY_BYTES = 64

USERNAME_PATTERN = '[a-z0-9._-]{3,30}'
MIN_PASSWORD, MAX_PASSWORD = 12, 128  # characters

LOGIN_SECONDS = 7 * 24 * 60 * 60
MAX_WRONG = 10  # passwords, and then the account takes no logins for a while
LOCK_SECONDS = 15 * 60

# Why someone can't sign up or log in. None of them repeats the password.
NOT_A_USERNAME = (f'{USERNAME} must have 3 to 30 characters: letters, digits, '
                  'dots, dashes and underscores')
NOT_A_PASSWORD = (f'{PASSWORD} must be text with {MIN_PASSWORD} to '
                  f'{MAX_PASSWORD} characters')
NOT_TEXT = f'{USERNAME} and {PASSWORD} must be text'
TAKEN = 'This username is taken'
WRONG = 'Wrong username or password'
LOCKED = (f'Too many wrong passwords. Try again in {LOCK_SECONDS // 60} '
          'minutes')


class TakenError(Exception):
    """Raised when someone signs up with a username that is in use."""


class WrongPasswordError(Exception):
    """Raised when no account has this username and password."""


class LockedError(Exception):
    """Raised while an account takes no logins, even with its password."""


def sign_up(username, password, proof, db=dbc.SE_DB):
    """
    Store a new account and return {username, token}, the username in small
    letters. proof is what Turnstile gave the person. Raises ValueError, with
    the reason, if any of the three is invalid, TakenError if the username is
    in use, and captcha.UnavailableError if the proof can't be checked.
    """
    if not isinstance(username, str) or not _is_username(username.lower()):
        raise ValueError(NOT_A_USERNAME)
    if not _is_password(password):
        raise ValueError(NOT_A_PASSWORD)
    username = username.lower()
    if _read(username, db):
        raise TakenError(TAKEN)
    captcha.check(proof)  # last, since it works only once
    account = {
        dbc.MONGO_ID: username,
        PASSWORD_HASH: generate_password_hash(password),
        WRONG_PASSWORDS: 0,
        LOCKED_UNTIL: 0,
    }
    try:
        dbc.create(ACCOUNTS_COLLECTION, account, db=db)
    except dbc.DuplicateError as err:  # someone took it just now
        raise TakenError(TAKEN) from err
    return _logged_in(account, db)


def log_in(username, password, db=dbc.SE_DB):
    """
    Check a username and password, and return what sign_up() does. Raises
    ValueError if they aren't text, WrongPasswordError if they don't match,
    and LockedError after too many wrong ones. An unknown username is answered
    sooner than a wrong password, but signing up says which ones are taken
    anyway.
    """
    if not isinstance(username, str) or not isinstance(password, str):
        raise ValueError(NOT_TEXT)
    username = username.lower()
    account = _count_try(username, db) if _is_username(username) else None
    if (not account or not _is_password(password)
            or not check_password_hash(account[PASSWORD_HASH], password)):
        raise WrongPasswordError(WRONG)
    dbc.update(ACCOUNTS_COLLECTION, {dbc.MONGO_ID: username},
               {WRONG_PASSWORDS: 0, LOCKED_UNTIL: 0}, db=db)
    return _logged_in(account, db)


def make_login(account, db=dbc.SE_DB):
    """Return a signed login for an account, given as it's stored."""
    return _signer(db).dumps([account[dbc.MONGO_ID], _code(account)])


def read_login(login, db=dbc.SE_DB):
    """
    Return the username a signed login is for, or None if it isn't valid: it
    was changed, has expired, or its account is gone.
    """
    try:
        username, code = _signer(db).loads(login, max_age=LOGIN_SECONDS)
    except (BadData, UnicodeEncodeError):
        return None
    account = _read(username, db)
    return username if account and _code(account) == code else None


def _logged_in(account, db):
    return {USERNAME: account[dbc.MONGO_ID], TOKEN: make_login(account, db)}


def _is_username(text):
    return re.fullmatch(USERNAME_PATTERN, text) is not None


def _is_password(value):
    """Whether it can be a password: no account has any other."""
    if (not isinstance(value, str)
            or not MIN_PASSWORD <= len(value) <= MAX_PASSWORD):
        return False
    try:
        value.encode()  # to work out a hash: JSON can hold half a character
    except UnicodeEncodeError:
        return False
    return True


def _read(username, db):
    return dbc.read_one(ACCOUNTS_COLLECTION, {dbc.MONGO_ID: username}, db=db)


def _count_try(username, db):
    """
    Count a password as wrong before checking it, so that many at the same
    moment can't get past the limit, and checking too many costs nothing.
    Return the account, or None if there's none. The last one allowed locks
    it, unless it turns out to be right.
    """
    while account := _read(username, db):
        now = time.time()
        if now < account[LOCKED_UNTIL]:
            raise LockedError(LOCKED)
        wrong = account[WRONG_PASSWORDS] + 1
        counted = {WRONG_PASSWORDS: wrong}
        if wrong == MAX_WRONG:
            counted = {WRONG_PASSWORDS: 0, LOCKED_UNTIL: now + LOCK_SECONDS}
        # only if nobody else has counted one since it was read
        if dbc.update(ACCOUNTS_COLLECTION, account, counted,
                      db=db).matched_count:
            return account
    return None


def _code(account):
    """
    A short code for an account, in each of its logins. A new account with
    the same username has another hash, so the old one's logins don't open it.
    """
    stored = account[PASSWORD_HASH].encode()
    return hashlib.sha256(stored).hexdigest()[:16]


def _signer(db):
    # a SHA-384 signature fills its last letter, so changing any letter of a
    # login breaks it
    return URLSafeTimedSerializer(
        _signing_key(db), signer_kwargs={'digest_method': hashlib.sha384})


def _signing_key(db):
    """
    The key that logins are signed with. The first time one is needed, make
    it. It's read again each time, so deleting it ends every login at once.
    """
    of_key = {dbc.MONGO_ID: SIGNING_KEY}
    while not (stored := dbc.read_one(SECRETS_COLLECTION, of_key, db=db)):
        try:
            dbc.create(SECRETS_COLLECTION, {
                **of_key, KEY: secrets.token_urlsafe(KEY_BYTES)}, db=db)
        except dbc.DuplicateError:
            pass  # another request made one just now, so use that one
    return stored[KEY]
