"""
Queries for the campaigns collection.

A campaign's status changes only through its lifecycle (see lifecycle.py).
Edits and actions take the campaign as it was read, and are saved only if
the stored one is still the same, so a change someone else makes in between
isn't overwritten.
"""
import areas.query as areas_qry
import data.db_connect as dbc
from access.validation import check_valid_campaign, is_whole
from campaigns.lifecycle import (DRAFT, ConflictError, next_status,
                                 status_after_edit)
from data.checks import check_fields

CAMPAIGNS_COLLECTION = 'campaigns'
ID = 'id'
NAME = 'name'
COUNTY_FIPS = 'county_fips'
AVAILABLE_DOSES = 'available_doses'
MOBILE_UNITS = 'mobile_units'
MAX_SITES = 'max_sites'
RADIUS_KM = 'radius_km'
OBJECTIVE = 'objective'
STATUS = 'status'
# The fields a campaign's results depend on
SETTINGS = (COUNTY_FIPS, AVAILABLE_DOSES, MOBILE_UNITS, MAX_SITES, RADIUS_KM,
            OBJECTIVE)
FIELDS = (NAME, *SETTINGS)  # what a planner gives; the server sets the rest
TEXT_FIELDS = (NAME, COUNTY_FIPS)

# Objectives
MAX_COVERAGE = 'max_coverage'
OBJECTIVES = (MAX_COVERAGE,)

# Why a campaign is rejected
BLANK = "can't be blank"
NOT_A_COUNT = 'must be a whole number of at least 0'
NOT_AN_OBJECTIVE = f'must be one of {OBJECTIVES}'
NO_AREAS = 'is not a county with areas loaded'
CHANGED = 'Someone changed or deleted this campaign after it was read'


def get_campaigns(db=dbc.SE_DB):
    """Return every campaign."""
    campaigns = dbc.read(CAMPAIGNS_COLLECTION, db=db, no_id=False)
    for campaign in campaigns:
        campaign[ID] = campaign.pop(dbc.MONGO_ID)
    return campaigns


def get_campaign(campaign_id, db=dbc.SE_DB):
    """Return the campaign with this id, or None if there's none."""
    campaign = dbc.read_one(CAMPAIGNS_COLLECTION, dbc.id_filter(campaign_id),
                            db=db)
    if campaign:
        campaign[ID] = campaign.pop(dbc.MONGO_ID)
    return campaign


def add_campaign(campaign, db=dbc.SE_DB):
    """
    Add a campaign, with every one of FIELDS, as a draft, and return its id.
    Raises ValueError, with the reason, if the campaign is invalid.
    """
    _check(campaign, db)
    doc = {**campaign, STATUS: DRAFT}
    return str(dbc.create(CAMPAIGNS_COLLECTION, doc, db=db).inserted_id)


def update_campaign(campaign, changes, db=dbc.SE_DB):
    """
    Change some of the FIELDS of a campaign, given as it was read, and
    return it as it is now: a draft, if any of its SETTINGS changed.
    Raises ValueError, with the reason, if the changed campaign is invalid,
    and ConflictError if it can't be edited now or has changed since.
    """
    status = status_after_edit(campaign[STATUS])
    edited = {**{field: campaign[field] for field in FIELDS}, **changes}
    _check(edited, db)
    if all(edited[field] == campaign[field] for field in SETTINGS):
        status = campaign[STATUS]
    return _save(campaign, {**edited, STATUS: status}, db)


def apply_action(campaign, action, db=dbc.SE_DB):
    """
    Take a lifecycle action on a campaign, given as it was read, and return
    it as it is now. Raises ConflictError if its status doesn't allow the
    action or it has changed since.
    """
    status = next_status(campaign[STATUS], action)
    return _save(campaign, {STATUS: status}, db)


def delete_campaign(campaign_id, db=dbc.SE_DB):
    """
    Delete a campaign, whatever its status. Returns False if there's no
    such campaign.
    """
    return bool(dbc.delete(CAMPAIGNS_COLLECTION, dbc.id_filter(campaign_id),
                           db=db))


def _save(campaign, changes, db):
    """Save changes to a campaign if it's still exactly as it was read."""
    as_read = {field: value for field, value in campaign.items()
               if field != ID}
    result = dbc.update(CAMPAIGNS_COLLECTION,
                        {**as_read, **dbc.id_filter(campaign[ID])}, changes,
                        db=db)
    # not modified_count: optimizing again saves the status it already has
    if not result.matched_count:
        raise ConflictError(CHANGED)
    return {**campaign, **changes}


def _check(campaign, db):
    """Raise ValueError, with the reason, if a campaign is invalid."""
    check_fields(campaign, FIELDS, TEXT_FIELDS)
    if not campaign[NAME].strip():
        raise ValueError(f'{NAME} {BLANK}')
    if campaign[OBJECTIVE] not in OBJECTIVES:
        raise ValueError(f'{OBJECTIVE} {NOT_AN_OBJECTIVE}: '
                         f'{campaign[OBJECTIVE]!r}')
    units = campaign[MOBILE_UNITS]
    if not is_whole(units) or units < 0:
        raise ValueError(f'{MOBILE_UNITS} {NOT_A_COUNT}: {units!r}')
    check_valid_campaign(campaign[RADIUS_KM], campaign[MAX_SITES],
                         campaign[AVAILABLE_DOSES])
    # the optimizer needs the county's areas
    county = {areas_qry.COUNTY_FIPS: campaign[COUNTY_FIPS]}
    if not dbc.read_one(areas_qry.AREAS_COLLECTION, county, db=db):
        raise ValueError(f'{COUNTY_FIPS} {campaign[COUNTY_FIPS]!r} {NO_AREAS}')
