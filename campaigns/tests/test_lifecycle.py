"""
Tests for the campaign lifecycle, against the diagram in ARCHITECTURE.md, so
the code and the document can't drift apart.
"""
import re
from pathlib import Path

import pytest

import campaigns.lifecycle as lc

ARCHITECTURE = Path(__file__).parents[2] / 'ARCHITECTURE.md'
DIAGRAM = re.compile(r'stateDiagram-v2\n(.*?)```', re.DOTALL)
ARROW = re.compile(r'(\S+) --> (\w+)(?:: (\S+))?')
START = '[*]'
AGAIN = 're-'  # re-optimize is the optimize action, done again


@pytest.fixture(scope='module')
def arrows():
    """Every (state, next state, action) in the diagram."""
    text = ARCHITECTURE.read_text(encoding='utf-8')
    return ARROW.findall(DIAGRAM.search(text).group(1))


@pytest.fixture(scope='module')
def transitions(arrows):
    """(state, action) -> the state it leads to, from the diagram."""
    moves = [((state, action.removeprefix(AGAIN)), next_state)
             for state, next_state, action in arrows if state != START]
    assert len(dict(moves)) == len(moves), 'two arrows for one action'
    return dict(moves)


def test_a_campaign_starts_where_the_diagram_does(arrows):
    starts = [next_state for state, next_state, _ in arrows if state == START]
    assert starts == [lc.DRAFT]


def test_the_table_has_the_states_in_the_diagram(transitions):
    states = {state for state, _ in transitions} | set(transitions.values())
    assert set(lc.STATE_TABLE) == states


def test_every_action_in_every_state(transitions):
    """Each one goes where the diagram says, or isn't allowed."""
    actions = {action for _, action in transitions}
    for row in lc.STATE_TABLE.values():
        actions |= set(row)
    for state in lc.STATE_TABLE:
        for action in actions:
            if (state, action) in transitions:
                assert (lc.next_status(state, action)
                        == transitions[state, action])
            else:
                with pytest.raises(lc.ConflictError):
                    lc.next_status(state, action)


def test_editing_is_allowed_in_draft_and_wherever_reopening_is(transitions):
    """Either way, the campaign is a draft afterwards."""
    for state in lc.STATE_TABLE:
        if state == lc.DRAFT or (state, lc.REOPEN) in transitions:
            assert lc.status_after_edit(state) == lc.DRAFT
        else:
            with pytest.raises(lc.ConflictError):
                lc.status_after_edit(state)
