"""
The states a campaign goes through, and the actions that move it between
them. This is the diagram under "Campaign lifecycle" in ARCHITECTURE.md.
"""
# states:
DRAFT = 'Draft'
OPTIMIZED = 'Optimized'
APPROVED = 'Approved'
DEPLOYED = 'Deployed'
ARCHIVED = 'Archived'

# actions:
OPTIMIZE = 'optimize'
APPROVE = 'approve'
REOPEN = 'reopen'
DEPLOY = 'deploy'
ARCHIVE = 'archive'

# state -> the actions it allows -> the state each one leads to
STATE_TABLE = {
    DRAFT: {
        OPTIMIZE: OPTIMIZED,
        ARCHIVE: ARCHIVED,
    },
    OPTIMIZED: {
        OPTIMIZE: OPTIMIZED,
        APPROVE: APPROVED,
        REOPEN: DRAFT,
    },
    APPROVED: {
        DEPLOY: DEPLOYED,
        REOPEN: DRAFT,
    },
    DEPLOYED: {
        ARCHIVE: ARCHIVED,
    },
    ARCHIVED: {},
}


class ConflictError(Exception):
    """
    Raised when a campaign can't be changed right now: its state doesn't
    allow it, or someone else has changed it first. It isn't a ValueError,
    so the API can't mistake it for invalid input.
    """


def next_status(status, action):
    """
    Return the state an action moves a campaign to.
    Raises ConflictError if its current state doesn't allow the action.
    """
    if action not in STATE_TABLE.get(status, {}):
        raise ConflictError(f"Can't {action} a campaign that is {status}")
    return STATE_TABLE[status][action]


def status_after_edit(status):
    """
    Return the state a campaign is in once its settings have changed.
    Editing reopens a campaign, since its old results no longer apply, so
    only a draft or one that can be reopened can be edited.
    Raises ConflictError for any other.
    """
    if status == DRAFT:
        return DRAFT
    if REOPEN not in STATE_TABLE.get(status, {}):
        raise ConflictError(f"Can't edit a campaign that is {status}")
    return STATE_TABLE[status][REOPEN]
