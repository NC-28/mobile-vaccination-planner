import io
import json
import urllib.error
import urllib.request

import pytest

import data.db_connect as dbc
import security.accounts as accounts
import security.captcha as captcha

SECRET = 'the tests\' own Turnstile secret'


class FakeCloudflare:
    """
    Answers instead of Cloudflare, the way it did on 2026-12-16: with a 400
    for a wrong secret, and a 200 that says no for a bad proof. Each of
    good_proofs works once.
    """
    def __init__(self):
        self.good_proofs = {'a person'}
        self.questions = []
        self.answer = None  # bytes or an error, instead of the usual ones

    def urlopen(self, request, timeout):
        assert request.full_url == captcha.VERIFY_URL
        assert request.get_header('Content-type') == 'application/json'
        assert timeout == captcha.TIMEOUT
        question = json.loads(request.data)
        self.questions.append(question)
        if isinstance(self.answer, Exception):
            raise self.answer
        if self.answer is not None:
            return io.BytesIO(self.answer)
        if question['secret'] != SECRET:
            raise urllib.error.HTTPError(request.full_url, 400, 'Bad Request',
                                         {}, io.BytesIO(b'{}'))
        good = question['response'] in self.good_proofs
        self.good_proofs.discard(question['response'])
        return io.BytesIO(json.dumps({
            captcha.SUCCESS: good,
            captcha.ERRORS: [] if good else ['timeout-or-duplicate'],
        }).encode())


@pytest.fixture(autouse=True)
def cloudflare(monkeypatch):
    """No test asks the real one."""
    fake = FakeCloudflare()
    monkeypatch.setattr(urllib.request, 'urlopen', fake.urlopen)
    monkeypatch.setenv(captcha.TURNSTILE_SECRET, SECRET)
    return fake


@pytest.fixture
def no_accounts():
    """Start with no accounts and no signing key, and drop any stored."""
    collections = (accounts.ACCOUNTS_COLLECTION, accounts.SECRETS_COLLECTION)
    for collection in collections:
        dbc.drop(collection, db=dbc.TEST_DB)
    yield
    for collection in collections:
        dbc.drop(collection, db=dbc.TEST_DB)
