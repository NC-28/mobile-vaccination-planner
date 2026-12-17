"""
Tests for what belongs to whom, and for how much one account can store, on
the real MongoDB.
"""
from concurrent.futures import ThreadPoolExecutor

import pytest

import data.db_connect as dbc
import security.owners as owners
from security.security import OWNER

COLLECTION = 'owners_tests'
ME, SOMEONE_ELSE = 'planner', 'plan'
LIMIT = 5


@pytest.fixture(autouse=True)
def no_items():
    dbc.connect_db()  # before several threads need it
    dbc.drop(COLLECTION, db=dbc.TEST_DB)
    yield
    dbc.drop(COLLECTION, db=dbc.TEST_DB)


def add(name, owner):
    return owners.add(COLLECTION, {'name': name}, owner, LIMIT,
                      db=dbc.TEST_DB)


def names(filt=None):
    return [item['name'] for item in dbc.read(COLLECTION, db=dbc.TEST_DB,
                                              filt=filt)]


def test_whose_an_item_is():
    """It's stored with its owner. Without one, it doesn't get the field."""
    ids = [add(name, owner) for name, owner in (
        ('mine', ME), ('theirs', SOMEONE_ELSE), ('loaded', None))]
    assert dbc.read(COLLECTION, db=dbc.TEST_DB, no_id=False) == [
        {dbc.MONGO_ID: ids[0], 'name': 'mine', OWNER: ME},
        {dbc.MONGO_ID: ids[1], 'name': 'theirs', OWNER: SOMEONE_ELSE},
        {dbc.MONGO_ID: ids[2], 'name': 'loaded'}]
    for owner, own, seen in ((ME, ['mine'], ['mine', 'loaded']),
                             (SOMEONE_ELSE, ['theirs'], ['theirs', 'loaded']),
                             ('nobody yet', [], ['loaded']),
                             (None, ['loaded'], ['loaded'])):
        assert names(owners.owned_by(owner)) == own
        assert names(owners.seen_by(owner)) == seen


def test_an_account_is_at_its_limit():
    """One more stores nothing, until another one is deleted."""
    ids = [add(str(i), ME) for i in range(LIMIT)]
    stored = names()
    for _ in range(2):
        with pytest.raises(ValueError, match=str(LIMIT)):
            add('one too many', ME)
        assert names() == stored
    for owner in (SOMEONE_ELSE, None):  # it's only for this account
        for _ in range(LIMIT):
            add('theirs', owner)
    dbc.delete(COLLECTION, dbc.id_filter(ids[0]), db=dbc.TEST_DB)
    add('another', ME)
    assert names(owners.owned_by(ME)) == [*stored[1:], 'another']


def test_what_nobody_owns_has_no_limit():
    for i in range(3 * LIMIT):
        add(str(i), None)
    assert len(names()) == 3 * LIMIT


def test_many_at_the_same_moment():
    """They can't all be the last one."""
    def try_to_add(i):
        try:
            return add(str(i), ME)
        except ValueError:
            return None
    with ThreadPoolExecutor(20) as pool:
        added = [item for item in pool.map(try_to_add, range(10 * LIMIT))
                 if item]
    stored = dbc.read(COLLECTION, db=dbc.TEST_DB, no_id=False)
    assert {item[dbc.MONGO_ID] for item in stored} == set(added)
    assert len(stored) <= LIMIT
