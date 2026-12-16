"""
Asks Cloudflare Turnstile whether a person is signing up, and not a script.
The sign-up form shows its widget, which gives the person a proof that works
once, for five minutes. Only a clear yes from Cloudflare counts.

Environment variable:
    TURNSTILE_SECRET: the widget's secret key. Without it, nobody can sign
        up. See .env.example in the repo root.
"""
import json
import os
import urllib.request
from http.client import HTTPException

TURNSTILE_SECRET = 'TURNSTILE_SECRET'
VERIFY_URL = 'https://challenges.cloudflare.com/turnstile/v0/siteverify'
MAX_PROOF = 2048  # characters, Cloudflare's own limit
TIMEOUT = 10  # seconds

# In Cloudflare's answer
SUCCESS = 'success'
ERRORS = 'error-codes'
BAD_PROOF = ('missing-input-response', 'invalid-input-response',
             'timeout-or-duplicate')

# Why someone can't sign up
NOT_A_PROOF = ("The check that you're a person didn't work, or is over "
               'five minutes old. Please do it again')
UNAVAILABLE = "Nobody can sign up right now. Please try again later"


class UnavailableError(Exception):
    """
    Raised when a proof can't be checked: the secret is missing or wrong, or
    Cloudflare can't be reached. It isn't the person's mistake.
    """


def check(proof):
    """
    Raise ValueError unless proof is a good one, and UnavailableError if
    there's no way to tell.
    """
    if not isinstance(proof, str) or not 0 < len(proof) <= MAX_PROOF:
        raise ValueError(NOT_A_PROOF)
    # strip() since values from an .env with Windows line ends end in \r
    secret = os.environ.get(TURNSTILE_SECRET, '').strip()
    if not secret:
        print(f'{TURNSTILE_SECRET} is not set, so nobody can sign up.')
        raise UnavailableError(UNAVAILABLE)
    answer = _ask({'secret': secret, 'response': proof})
    if answer.get(SUCCESS) is True:
        return
    errors = answer.get(ERRORS)
    if (answer.get(SUCCESS) is False and isinstance(errors, list) and errors
            and all(error in BAD_PROOF for error in errors)):
        raise ValueError(NOT_A_PROOF)
    print(f"Turnstile didn't check a proof: {errors}")
    raise UnavailableError(UNAVAILABLE)


def _ask(question):
    """Send Cloudflare a question, and return its answer as a dict."""
    request = urllib.request.Request(
        VERIFY_URL, data=json.dumps(question).encode(),
        headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            answer = json.load(response)
    except (OSError, HTTPException, ValueError) as err:
        # a wrong secret gets a 400, which is an OSError here
        print(f"Turnstile didn't answer: {err}")
        raise UnavailableError(UNAVAILABLE) from err
    if not isinstance(answer, dict):
        raise UnavailableError(UNAVAILABLE)
    return answer
