"""
Reads who can do what from the table under "Permissions" in ARCHITECTURE.md,
for the tests that compare the code with it.
"""
import re
from pathlib import Path

import security.security as sec

ARCHITECTURE = Path(__file__).parents[2] / 'ARCHITECTURE.md'
TABLE = re.compile(r'## Permissions\n.*?\n((?:\|[^\n]*\n)+)', re.DOTALL)
ACTIONS = {'Create': sec.CREATE, 'Read': sec.READ, 'Update': sec.UPDATE,
           'Delete': sec.DELETE}
FEATURE = re.compile('`(.*)`')
LOADED = 'loaded'  # in the rows for what nobody owns

# Who asks, and what each cell of the table lets them do
VISITOR, OWNER, SOMEONE_ELSE = 'a visitor', 'the owner', 'someone else'
WHO = (VISITOR, OWNER, SOMEONE_ELSE)
ALLOWED = {'Everyone': set(WHO),
           'With an account': {OWNER, SOMEONE_ELSE},
           'Its owner': {OWNER},
           'Nobody': set()}


def read_table():
    """
    Return {(feature, whether it's loaded, action): who is allowed}. Only
    people add items, so a loaded one's cell for creating is empty.
    """
    text = ARCHITECTURE.read_text(encoding='utf-8')
    header, _, *rows = [
        [cell.strip() for cell in line.strip().strip('|').split('|')]
        for line in TABLE.search(text).group(1).splitlines()]
    actions = [ACTIONS[name] for name in header[1:]]
    table = {}
    for item, *cells in rows:
        feature, loaded = FEATURE.match(item).group(1), LOADED in item
        for action, cell in zip(actions, cells, strict=True):
            if cell:
                assert (feature, loaded, action) not in table
                table[feature, loaded, action] = ALLOWED[cell]
            else:
                assert loaded and action == sec.CREATE
    return table
