"""
Tests for checking that a person is signing up. conftest.py has a stand-in
for Cloudflare.
"""
import json
from http.client import IncompleteRead
from urllib.error import HTTPError, URLError

import pytest

import security.captcha as captcha

PROOF = 'a person'
NO = {captcha.SUCCESS: False}


def test_a_good_proof(cloudflare, monkeypatch):
    """The secret can have the line end of a Windows .env."""
    secret = captcha.os.environ[captcha.TURNSTILE_SECRET]
    monkeypatch.setenv(captcha.TURNSTILE_SECRET, f'{secret}\r')
    captcha.check(PROOF)
    assert cloudflare.questions == [{'secret': secret, 'response': PROOF}]


def test_a_proof_works_once():
    captcha.check(PROOF)
    with pytest.raises(ValueError):
        captcha.check(PROOF)


def test_a_proof_can_be_as_long_as_cloudflare_allows(cloudflare):
    longest = 'x' * captcha.MAX_PROOF
    cloudflare.good_proofs.add(longest)
    captcha.check(longest)


@pytest.mark.parametrize('error', sorted(captcha.BAD_PROOF))
def test_cloudflare_says_no(cloudflare, error):
    cloudflare.answer = json.dumps({**NO, captcha.ERRORS: [error]}).encode()
    with pytest.raises(ValueError):
        captcha.check(PROOF)


@pytest.mark.parametrize('proof', [
    None, '', 5, True, [PROOF], {'$gt': ''}, 'x' * (captcha.MAX_PROOF + 1)],
    ids=lambda proof: str(proof)[:9])
def test_no_proof_at_all(cloudflare, proof):
    """Cloudflare isn't asked."""
    with pytest.raises(ValueError):
        captcha.check(proof)
    assert not cloudflare.questions


@pytest.mark.parametrize('secret', [None, '', ' ', '\r'], ids=repr)
def test_without_a_secret(cloudflare, monkeypatch, secret):
    if secret is None:
        monkeypatch.delenv(captcha.TURNSTILE_SECRET)
    else:
        monkeypatch.setenv(captcha.TURNSTILE_SECRET, secret)
    with pytest.raises(captcha.UnavailableError):
        captcha.check(PROOF)
    assert not cloudflare.questions


def test_a_wrong_secret(monkeypatch, capsys):
    """It isn't in the log either."""
    monkeypatch.setenv(captcha.TURNSTILE_SECRET, 'wrong')
    with pytest.raises(captcha.UnavailableError):
        captcha.check(PROOF)
    log = ''.join(capsys.readouterr())
    assert log
    assert 'wrong' not in log and PROOF not in log


@pytest.mark.parametrize('answer', [
    URLError('no route'), TimeoutError(), ConnectionResetError(),
    IncompleteRead(b''), HTTPError(captcha.VERIFY_URL, 503, 'busy', {}, None),
    b'', b'<html>', b'\xff', b'null', b'[]', b'true',
    *(json.dumps(answer).encode() for answer in (
        {}, NO, {captcha.SUCCESS: 'true'}, {captcha.SUCCESS: 1},
        {captcha.SUCCESS: None, captcha.ERRORS: ['timeout-or-duplicate']},
        {**NO, captcha.ERRORS: []}, {**NO, captcha.ERRORS: 'no'},
        {**NO, captcha.ERRORS: {}}, {**NO, captcha.ERRORS: [{}]},
        {**NO, captcha.ERRORS: ['internal-error']},
        {**NO, captcha.ERRORS: ['timeout-or-duplicate', 'bad-request']}))],
    ids=repr)
def test_no_clear_answer(cloudflare, answer):
    """Then nobody can sign up, but it isn't their mistake."""
    cloudflare.answer = answer
    with pytest.raises(captcha.UnavailableError):
        captcha.check(PROOF)
