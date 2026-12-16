"""
Queries for the campaigns collection.

A campaign's status changes only through its lifecycle (see lifecycle.py).
Edits and actions take the campaign as it was read, and are saved only if
the stored one is still the same, so a change someone else makes in between
isn't overwritten. Each campaign has an owner, the person who added it, and
only sends out their units.

What the optimizer recommends for a campaign is in the deployments
collection. The campaign has the id of the current one, and older ones are
deleted.
"""
import areas.query as areas_qry
import data.db_connect as dbc
import deployments.query as deployments_qry
import mobile_units.query as units_qry
from access.validation import check_count, check_radius
from campaigns.lifecycle import (DRAFT, OPTIMIZE, ConflictError, next_status,
                                 status_after_edit)
from data.checks import check_date, check_fields
from security.owners import add, owned_by
from security.security import OWNER

CAMPAIGNS_COLLECTION = 'campaigns'
ID = 'id'
NAME = 'name'
COUNTY_FIPS = 'county_fips'
AVAILABLE_DOSES = 'available_doses'
UNIT_IDS = 'unit_ids'  # the mobile units it sends out
FIRST_DAY = 'first_day'  # they go out from this day
LAST_DAY = 'last_day'  # to this one, both like 2027-01-11
RADIUS_KM = 'radius_km'
OBJECTIVE = 'objective'
STATUS = 'status'
DEPLOYMENT_ID = 'deployment_id'  # its current results, None for a draft
# The fields a campaign's results depend on
SETTINGS = (COUNTY_FIPS, AVAILABLE_DOSES, UNIT_IDS, FIRST_DAY, LAST_DAY,
            RADIUS_KM, OBJECTIVE)
FIELDS = (NAME, *SETTINGS)  # what a planner gives; the server sets the rest
TEXT_FIELDS = (NAME, COUNTY_FIPS)

# Objectives
MAX_COVERAGE = 'max_coverage'
OBJECTIVES = (MAX_COVERAGE,)

MAX_DAYS_APART = 366  # the last day is at most a year after the first
MAX_CAMPAIGNS = 20  # for each account

# Why a campaign is rejected
BLANK = "can't be blank"
NOT_AN_OBJECTIVE = f'must be one of {OBJECTIVES}'
NO_AREAS = 'is not a county with areas loaded'
NOT_UNITS = 'must be a list of the ids of one or more mobile units, each once'
CANNOT_GO = "has mobile units that don't exist or can't be sent out"
NOT_A_LAST_DAY = (f"can't be before {FIRST_DAY}, or over {MAX_DAYS_APART} "
                  'days after it')
CHANGED = 'Someone changed or deleted this campaign after it was read'
NO_RESULTS = "A campaign can't be optimized without its results"


def get_campaigns(owner=None, db=dbc.SE_DB):
    """Return every campaign of one person, or those nobody owns."""
    campaigns = dbc.read(CAMPAIGNS_COLLECTION, db=db, no_id=False,
                         filt=owned_by(owner))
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


def add_campaign(campaign, owner=None, db=dbc.SE_DB):
    """
    Add a campaign, with every one of FIELDS, for its owner, as a draft, and
    return its id. The objective can be left out, as long as there's only one
    to choose. Raises ValueError, with the reason, if the campaign is invalid
    or they have MAX_CAMPAIGNS already.
    """
    campaign = {OBJECTIVE: MAX_COVERAGE, **campaign}
    _check(campaign, db)
    _units_to_send(campaign[UNIT_IDS], owner, db)
    doc = {**campaign, STATUS: DRAFT, DEPLOYMENT_ID: None}
    return add(CAMPAIGNS_COLLECTION, doc, owner, MAX_CAMPAIGNS, db=db)


def update_campaign(campaign, changes, db=dbc.SE_DB):
    """
    Change some of the FIELDS of a campaign, given as it was read, and
    return it as it is now: a draft, if any of its SETTINGS changed.
    Raises ValueError, with the reason, if the changed campaign is invalid,
    and ConflictError if it can't be edited now or has changed since. Its
    units are only checked if they change, so that it can still be renamed
    once one of them has broken down or was deleted.
    """
    status = status_after_edit(campaign[STATUS])
    edited = {**{field: campaign[field] for field in FIELDS}, **changes}
    _check(edited, db)
    if edited[UNIT_IDS] != campaign[UNIT_IDS]:
        _units_to_send(edited[UNIT_IDS], campaign.get(OWNER), db)
    if all(edited[field] == campaign[field] for field in SETTINGS):
        status = campaign[STATUS]
    return _save(campaign, {**edited, STATUS: status}, db)


def apply_action(campaign, action, db=dbc.SE_DB):
    """
    Take a lifecycle action on a campaign, given as it was read, and return
    it as it is now. Raises ConflictError if its status doesn't allow the
    action or it has changed since. Optimizing needs save_results() instead.
    """
    if action == OPTIMIZE:
        raise ValueError(NO_RESULTS)
    status = next_status(campaign[STATUS], action)
    return _save(campaign, {STATUS: status}, db)


def save_results(campaign, deployment_id, db=dbc.SE_DB):
    """
    Mark a campaign, given as it was read before the optimizer ran, as
    optimized, with its results in this deployment. Return it as it is now.
    Raises ConflictError as apply_action() does.
    """
    status = next_status(campaign[STATUS], OPTIMIZE)
    return _save(campaign, {STATUS: status, DEPLOYMENT_ID: deployment_id}, db)


def delete_campaign(campaign_id, db=dbc.SE_DB):
    """
    Delete a campaign, whatever its status, and then its results and
    scenarios. Returns False if there's no such campaign.
    """
    deleted = dbc.delete(CAMPAIGNS_COLLECTION, dbc.id_filter(campaign_id),
                         db=db)
    # even if it's already gone, since an earlier try may have stopped here
    deployments_qry.delete_deployments(campaign_id, db=db)
    return bool(deleted)


def check_settings(settings, owner=None, db=dbc.SE_DB):
    """
    Return the units that the settings of someone's campaign send out. Raise
    ValueError, with the reason, if the optimizer can't use them: a limit or a
    day is invalid, the county has no areas, or one of those units can't go.
    """
    _check_limits(settings, db)
    return _units_to_send(settings[UNIT_IDS], owner, db)


def _save(campaign, changes, db):
    """
    Save changes to a campaign, its status among them, if it's still exactly
    as it was read. A draft's old results no longer apply, so it has none.
    Results that it no longer names are deleted.
    """
    if changes[STATUS] == DRAFT:
        changes = {**changes, DEPLOYMENT_ID: None}
    as_read = {field: value for field, value in campaign.items()
               if field != ID}
    result = dbc.update(CAMPAIGNS_COLLECTION,
                        {**as_read, **dbc.id_filter(campaign[ID])}, changes,
                        db=db)
    # not modified_count: optimizing again saves the status it already has
    if not result.matched_count:
        raise ConflictError(CHANGED)
    saved = {**campaign, **changes}
    old_results = campaign.get(DEPLOYMENT_ID)
    if old_results and saved[DEPLOYMENT_ID] != old_results:
        deployments_qry.delete_deployment(old_results, db=db)
    return saved


def _check(campaign, db):
    """
    Raise ValueError, with the reason, if a campaign is invalid, but for its
    units, which _units_to_send() checks.
    """
    check_fields(campaign, FIELDS, TEXT_FIELDS)
    if not campaign[NAME].strip():
        raise ValueError(f'{NAME} {BLANK}')
    if campaign[OBJECTIVE] not in OBJECTIVES:
        raise ValueError(f'{OBJECTIVE} {NOT_AN_OBJECTIVE}: '
                         f'{campaign[OBJECTIVE]!r}')
    _check_limits(campaign, db)


def _check_limits(campaign, db):
    """Check the settings that don't depend on the units."""
    check_radius(campaign[RADIUS_KM])
    check_count(AVAILABLE_DOSES, campaign[AVAILABLE_DOSES])
    first = check_date(FIRST_DAY, campaign[FIRST_DAY])
    last = check_date(LAST_DAY, campaign[LAST_DAY])
    if not 0 <= (last - first).days <= MAX_DAYS_APART:
        raise ValueError(f'{LAST_DAY} {NOT_A_LAST_DAY}: {campaign[LAST_DAY]}')
    county = {areas_qry.COUNTY_FIPS: campaign[COUNTY_FIPS]}
    if not dbc.read_one(areas_qry.AREAS_COLLECTION, county, db=db):
        raise ValueError(f'{COUNTY_FIPS} {campaign[COUNTY_FIPS]!r} {NO_AREAS}')


def _units_to_send(unit_ids, owner, db):
    """
    Return the owner's units with these ids. Raise ValueError, with the
    reason, if there are none, one is listed twice, or one can't go or isn't
    theirs, which looks the same as one that isn't stored.
    """
    if not (isinstance(unit_ids, list) and unit_ids
            and all(isinstance(unit_id, str) for unit_id in unit_ids)
            and len(set(unit_ids)) == len(unit_ids)):
        raise ValueError(f'{UNIT_IDS} {NOT_UNITS}: {unit_ids!r}')
    units = {unit[units_qry.ID]: unit
             for unit in units_qry.get_units(owner, db=db)}
    cannot_go = [units.get(unit_id, {}).get(units_qry.NAME, unit_id)
                 for unit_id in unit_ids
                 if not units.get(unit_id, {}).get(units_qry.ACTIVE)]
    if cannot_go:
        raise ValueError(f'{UNIT_IDS} {CANNOT_GO}: {cannot_go}')
    return [units[unit_id] for unit_id in unit_ids]
