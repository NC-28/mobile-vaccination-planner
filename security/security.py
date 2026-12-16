"""
Who can do what with each kind of item that people add.

The table under "Permissions" in ARCHITECTURE.md says the same, and the tests
read it from there. security.md explains the design.

Our record format is:

{
    feature_name1: {
        create: {
            checks: {
                login: True,
                owner: False,
                # etc.
            },
        },
        read: # etc.
        update: # etc.
        delete: # etc.
    },
    feature_name2: # etc.
}
"""

CREATE = 'create'
READ = 'read'
UPDATE = 'update'
DELETE = 'delete'
CHECKS = 'checks'

# Checks:
LOGIN = 'login'  # only with an account
OWNER = 'owner'  # only whoever added the item, whose name it has here too

# Features:
VACCINATION_SITES = 'vaccination_sites'
CANDIDATE_SITES = 'candidate_sites'
CAMPAIGNS = 'campaigns'  # with their results, scenarios and routes
MOBILE_UNITS = 'mobile_units'

WITH_AN_ACCOUNT = {CHECKS: {LOGIN: True, OWNER: False}}
ONLY_THE_OWNER = {CHECKS: {LOGIN: True, OWNER: True}}
# Without a login, so whoever asks sees the items that nobody owns
THE_OWNER_OR_ALL = {CHECKS: {LOGIN: False, OWNER: True}}

SITE_RECS = {
    CREATE: WITH_AN_ACCOUNT,
    READ: THE_OWNER_OR_ALL,
    UPDATE: ONLY_THE_OWNER,
    DELETE: ONLY_THE_OWNER,
}
PRIVATE_RECS = {**SITE_RECS, READ: ONLY_THE_OWNER}

security_recs = {
    VACCINATION_SITES: SITE_RECS,
    CANDIDATE_SITES: SITE_RECS,
    CAMPAIGNS: PRIVATE_RECS,
    MOBILE_UNITS: PRIVATE_RECS,
}


def needs_login(feature, action):
    """
    Whether an action on this kind of item is only for people with an
    account. Raises KeyError for a feature or an action there's no record
    of, so that a typo can't open anything.
    """
    return security_recs[feature][action][CHECKS][LOGIN]


def is_permitted(feature, action, account, item=None):
    """
    Whether an account, given by its username, or None for a visitor, can
    take an action on an item. Creating is the only one without an item.
    What has no owner, such as the loaded sites, is there for everyone or
    for nobody, so give it the item as it's stored: a copy that leaves the
    owner out would look like one of those. Raises KeyError as needs_login()
    does.
    """
    login = needs_login(feature, action)
    if login and account is None:
        return False
    if not security_recs[feature][action][CHECKS][OWNER]:
        return True
    owner = item.get(OWNER)
    if owner is None:
        return not login
    return owner == account
