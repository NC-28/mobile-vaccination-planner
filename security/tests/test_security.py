"""
Tests for the permission rules, against the table in ARCHITECTURE.md, so the
code and the design can't drift apart.
"""
import pytest

import security.security as sec
from security.tests.architecture import (OWNER, SOMEONE_ELSE, VISITOR, WHO,
                                         read_table)

ACCOUNTS = {VISITOR: None, OWNER: 'nihaal', SOMEONE_ELSE: 'nihaa'}
OWNED, LOADED = {sec.OWNER: ACCOUNTS[OWNER]}, {}
ACTIONS = (sec.CREATE, sec.READ, sec.UPDATE, sec.DELETE)


@pytest.fixture(scope='module')
def table():
    return read_table()


def test_the_table_has_every_rule(table):
    """And the code has every rule in the table."""
    assert ({(feature, action) for feature, _, action in table}
            == {(feature, action) for feature, recs in
                sec.security_recs.items() for action in recs}
            == {(feature, action) for feature in sec.security_recs
                for action in ACTIONS})


def test_every_rule_is_the_tables(table):
    for (feature, loaded, action), allowed in table.items():
        item = LOADED if loaded else OWNED
        if action == sec.CREATE:
            item = None  # there's none yet
        assert {who for who in WHO if sec.is_permitted(
            feature, action, ACCOUNTS[who], item)} == allowed


def test_only_visitors_are_asked_to_log_in(table):
    """Wherever the table has nothing for them, and nowhere else."""
    for feature in sec.security_recs:
        for action in ACTIONS:
            open_to_visitors = any(
                VISITOR in table.get((feature, loaded, action), ())
                for loaded in (True, False))
            assert sec.needs_login(feature, action) != open_to_visitors


@pytest.mark.parametrize('nobodys', [{}, {sec.OWNER: None}])
def test_what_nobody_owns(nobodys):
    """
    Everyone sees a site, and nobody can change it. Nobody sees a campaign or
    a mobile unit, such as one from before there were accounts.
    """
    sites = (sec.VACCINATION_SITES, sec.CANDIDATE_SITES)
    for feature in sec.security_recs:
        for account in ACCOUNTS.values():
            assert sec.is_permitted(feature, sec.READ, account,
                                    nobodys) == (feature in sites)
            for action in (sec.UPDATE, sec.DELETE):
                assert not sec.is_permitted(feature, action, account, nobodys)


@pytest.mark.parametrize('feature, action', [
    ('people', sec.READ), (sec.CAMPAIGNS, 'optimize'), (None, None)])
def test_a_typo_opens_nothing(feature, action):
    for check in (sec.needs_login, lambda *args: sec.is_permitted(
            *args, ACCOUNTS[OWNER], OWNED)):
        with pytest.raises(KeyError):
            check(feature, action)
