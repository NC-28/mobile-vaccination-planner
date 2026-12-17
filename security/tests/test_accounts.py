"""
Tests for signing up and logging in, on the real MongoDB. What is stored is
read directly from the database. conftest.py has a stand-in for Cloudflare.
"""
import itertools
import string
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from werkzeug.security import check_password_hash

import data.db_connect as dbc
import security.accounts as acc
import security.captcha as captcha

NAME, PASSWORD, PROOF = 'planner', 'a long password', 'a person'
WRONG = 'the wrong password'
HALF_A_CHARACTER = '\ud83d'  # JSON can hold one, but it can't be encoded

A_WEEK = timedelta(days=7).total_seconds()  # how long a login lasts
MAX_WRONG = 10  # passwords, and then an account takes no logins
A_WHILE = timedelta(minutes=15).total_seconds()  # for this long

# In the order in which base64 gives them their bits
LETTERS = (string.ascii_uppercase + string.ascii_lowercase + string.digits
           + '-_')

NOT_TEXTS = (None, 5, True, [NAME], {'$gt': ''}, {'$ne': None})
BAD_NAMES = ('', 'ab', 'x' * 31, 'two words', ' planner', 'planner\n',
             'a@b.com', 'josé', '$where', 'a/b', HALF_A_CHARACTER * 3,
             *NOT_TEXTS)
BAD_PASSWORDS = ('', 'x' * 11, 'x' * 129, HALF_A_CHARACTER * 12, *NOT_TEXTS)

pytestmark = pytest.mark.usefixtures('no_accounts')


def in_database(collection=acc.ACCOUNTS_COLLECTION):
    """Every stored account, or secret, by id."""
    return {doc.pop(dbc.MONGO_ID): doc for doc in dbc.read(
        collection, db=dbc.TEST_DB, no_id=False)}


def sign_up(name=NAME, password=PASSWORD, proof=PROOF):
    return acc.sign_up(name, password, proof, db=dbc.TEST_DB)


def log_in(name=NAME, password=PASSWORD):
    return acc.log_in(name, password, db=dbc.TEST_DB)


def reads(answer):
    """Who the login in an answer is for."""
    return acc.read_login(answer[acc.TOKEN], db=dbc.TEST_DB)


def delete(name=NAME):
    dbc.delete(acc.ACCOUNTS_COLLECTION, {dbc.MONGO_ID: name}, db=dbc.TEST_DB)


@pytest.fixture
def sign_up_more(cloudflare):
    """Signs up each name with the same password."""
    def more(*names):
        answers = []
        for name in names:
            cloudflare.good_proofs.add(PROOF)
            answers.append(sign_up(name))
        return answers
    return more


@pytest.fixture
def clock(monkeypatch):
    """A clock to move on: clock[0] is the time."""
    now = [time.time()]
    monkeypatch.setattr(time, 'time', lambda: now[0])
    return now


def test_sign_up_then_log_in():
    for answer in (sign_up(), log_in()):
        assert answer == {acc.USERNAME: NAME, acc.TOKEN: answer[acc.TOKEN]}
        assert reads(answer) == NAME


def test_the_password_is_not_stored_or_printed(sign_up_more, capsys):
    """Only a hash, and two people with the same one get different hashes."""
    sign_up_more(NAME, 'someone')
    log_in()
    with pytest.raises(acc.WrongPasswordError):
        log_in(password=WRONG)
    stored = in_database()
    hashes = {account[acc.PASSWORD_HASH] for account in stored.values()}
    assert len(hashes) == len(stored) == 2
    assert all(check_password_hash(stored_hash, PASSWORD)
               for stored_hash in hashes)
    key = in_database(acc.SECRETS_COLLECTION)[acc.SIGNING_KEY][acc.KEY]
    seen = str(stored) + ''.join(capsys.readouterr())
    for secret in (PASSWORD, WRONG, PROOF, key):
        assert secret not in seen


@pytest.mark.parametrize('name', [
    'abc', 'x' * 30, 'A.b-c_9', 'PLANNER', '---', '123'])
def test_a_name_in_capitals_is_the_same_one(name):
    answer = sign_up(name)
    assert answer[acc.USERNAME] == name.lower()
    assert set(in_database()) == {name.lower()}
    for typed in (name, name.upper(), name.lower()):
        assert log_in(typed)[acc.USERNAME] == name.lower()


@pytest.mark.parametrize('password', [
    'x' * 12, 'x' * 128, ' ' * 12, 'пароль пароль', '🔑' * 12, '\0' * 12],
    ids=lambda password: repr(password)[:9])
def test_a_password_can_have_any_characters(password):
    sign_up(password=password)
    assert log_in(password=password)
    with pytest.raises(acc.WrongPasswordError):
        log_in(password=password[:-1] + '?')


@pytest.mark.parametrize('given, error', [
    *(((name, PASSWORD, PROOF), ValueError) for name in BAD_NAMES),
    *(((NAME, password, PROOF), ValueError) for password in BAD_PASSWORDS),
    *((('someone', PASSWORD, proof), ValueError)
      for proof in ('a script', '', *NOT_TEXTS)),
    *(((name, PASSWORD, PROOF), acc.TakenError) for name in (
        'someone', 'SomeOne')),
], ids=lambda value: repr(value)[:40])
def test_nothing_is_stored(sign_up_more, given, error):
    """For a bad name, password or proof, or a name that's taken."""
    if error is acc.TakenError:
        sign_up_more('someone')
    before = in_database()
    with pytest.raises(error):
        sign_up(*given)
    assert in_database() == before


@pytest.mark.parametrize('given', [
    ('ab', PASSWORD), (NAME, 'short'), ('someone', PASSWORD)], ids=str)
def test_the_proof_is_checked_last(sign_up_more, cloudflare, given):
    """It works once, so a mistake elsewhere doesn't use it up."""
    sign_up_more('someone')
    cloudflare.good_proofs.add(PROOF)
    with pytest.raises((ValueError, acc.TakenError)):
        sign_up(*given)
    assert sign_up()


def test_nobody_signs_up_if_cloudflare_cannot_be_asked(cloudflare):
    cloudflare.answer = OSError()
    with pytest.raises(captcha.UnavailableError):
        sign_up()
    assert in_database() == {}


def test_two_people_take_a_name_at_the_same_moment(monkeypatch):
    """MongoDB keeps the first, whose password still works."""
    sign_up()
    monkeypatch.setattr(acc, '_read', lambda *args: None)  # not taken yet
    monkeypatch.setattr(captcha, 'check', lambda proof: None)
    with pytest.raises(acc.TakenError):
        sign_up(password='another password')
    monkeypatch.undo()
    assert log_in()


@pytest.mark.parametrize('name, password', [
    (NAME, WRONG), ('someone', PASSWORD), (NAME, PASSWORD.upper()),
    *((name, PASSWORD) for name in BAD_NAMES if isinstance(name, str)),
    *((NAME, password) for password in BAD_PASSWORDS
      if isinstance(password, str))], ids=lambda value: repr(value)[:20])
def test_a_wrong_name_or_password(name, password):
    sign_up()
    with pytest.raises(acc.WrongPasswordError):
        log_in(name, password)


@pytest.mark.parametrize('value', NOT_TEXTS, ids=str)
def test_logging_in_with_something_else(value):
    """Such as a MongoDB query that every account matches."""
    sign_up()
    for given in ((value, PASSWORD), (NAME, value)):
        with pytest.raises(ValueError):
            log_in(*given)


def test_a_login_lasts_a_week(clock):
    answer = sign_up()
    clock[0] += A_WEEK
    assert reads(answer) == NAME
    clock[0] += 1
    assert reads(answer) is None


def test_a_changed_login():
    """
    Whichever character changes. The last one may have bits that mean nothing,
    so it's changed to the letters next to it too.
    """
    login = sign_up()[acc.TOKEN]
    for i, old in enumerate(login):
        at = LETTERS.find(old)
        for new in {*LETTERS[::7], LETTERS[at - 1], LETTERS[(at + 1) % 64],
                    '.', '!'} - {old}:
            changed = login[:i] + new + login[i + 1:]
            assert acc.read_login(changed, db=dbc.TEST_DB) is None


@pytest.mark.parametrize('login', [
    '', '.', '..', '...', 'abc', 'a.b.c', NAME, '\0', 'é.é.é',
    HALF_A_CHARACTER, 'x' * 100_000, '.' * 100_000,
    f'{NAME}.{"_" * 12}.{"_" * 64}'], ids=lambda login: repr(login)[:20])
def test_something_that_is_not_a_login(login):
    sign_up()
    assert acc.read_login(login, db=dbc.TEST_DB) is None


def test_a_deleted_accounts_login(sign_up_more):
    """It doesn't open the account of whoever takes the name next."""
    answer, = sign_up_more(NAME)
    delete()
    assert reads(answer) is None
    assert reads(*sign_up_more(NAME)) == NAME
    assert reads(answer) is None


def test_one_signing_key_is_made(sign_up_more):
    """It's long, and the same for everyone."""
    answers = sign_up_more(NAME, 'someone')
    stored = in_database(acc.SECRETS_COLLECTION)
    assert list(stored) == [acc.SIGNING_KEY]
    assert len(stored[acc.SIGNING_KEY][acc.KEY]) >= acc.KEY_BYTES
    assert [reads(answer) for answer in answers] == [NAME, 'someone']


def test_without_the_key_every_login_ends():
    """The app makes another, which is a different one."""
    answer = sign_up()
    before = in_database(acc.SECRETS_COLLECTION)
    dbc.drop(acc.SECRETS_COLLECTION, db=dbc.TEST_DB)
    assert reads(answer) is None
    assert in_database(acc.SECRETS_COLLECTION) != before
    assert reads(log_in()) == NAME


def test_two_requests_make_the_key_at_the_same_moment(monkeypatch):
    """Both use the one that MongoDB keeps."""
    create = dbc.create

    def someone_is_first(collection, doc, db):
        monkeypatch.undo()
        create(collection, {**doc, acc.KEY: 'theirs'}, db=db)
        return create(collection, doc, db=db)
    monkeypatch.setattr(dbc, 'create', someone_is_first)
    assert acc._signing_key(dbc.TEST_DB) == 'theirs'
    assert in_database(acc.SECRETS_COLLECTION) == {
        acc.SIGNING_KEY: {acc.KEY: 'theirs'}}


def guess(times):
    for _ in range(times):
        with pytest.raises(acc.WrongPasswordError):
            log_in(password=WRONG)


def test_too_many_wrong_passwords(sign_up_more, clock, monkeypatch):
    """
    Then not even the right one works, until the time is up, and no more
    hashes are worked out. Nobody else is affected, nor is an older login.
    """
    answer, _ = sign_up_more(NAME, 'someone')
    guess(MAX_WRONG)
    with monkeypatch.context() as without_hashes:
        without_hashes.setattr(acc, 'check_password_hash', None)
        for password in (WRONG, PASSWORD):
            with pytest.raises(acc.LockedError):
                log_in(password=password)
    assert reads(answer) == NAME
    assert log_in('someone')
    clock[0] += A_WHILE - 1
    with pytest.raises(acc.LockedError):
        log_in()
    clock[0] += 1
    assert log_in()


def test_the_next_lock_takes_as_many_wrong_ones(clock):
    sign_up()
    guess(MAX_WRONG)
    clock[0] += A_WHILE
    guess(MAX_WRONG)
    with pytest.raises(acc.LockedError):
        log_in()


def test_the_right_password_starts_the_count_again():
    sign_up()
    for wrong in (1, MAX_WRONG - 1, MAX_WRONG - 1):
        guess(wrong)
        assert log_in()


def test_many_wrong_passwords_at_the_same_moment():
    """No more of them are checked than one after the other."""
    sign_up()

    def outcome(_):
        try:
            log_in(password=WRONG)
        except (acc.WrongPasswordError, acc.LockedError) as error:
            return type(error)
    with ThreadPoolExecutor(20) as pool:
        outcomes = list(pool.map(outcome, range(3 * MAX_WRONG)))
    assert outcomes.count(acc.WrongPasswordError) == MAX_WRONG
    assert outcomes.count(acc.LockedError) == 2 * MAX_WRONG


def test_guessing_names_stores_nothing():
    sign_up()
    before = in_database()
    for name in map(''.join, itertools.product('abc', repeat=3)):
        with pytest.raises(acc.WrongPasswordError):
            log_in(name)
    assert in_database() == before
