"""
Runs the optimizer on stored campaigns, with the areas and sites in MongoDB,
and saves what it recommends: for the campaign as it is, or for a scenario,
with some of its settings changed. It uses the loaded sites and the ones that
the campaign's owner added.
"""
import areas.query as areas_qry
import campaigns.query as campaigns_qry
import candidate_sites.query as candidates_qry
import data.db_connect as dbc
import deployments.query as qry
import mobile_units.query as units_qry
import vaccination_sites.query as sites_qry
from access.optimizer import (DOSES_ALLOCATED, DOSES_UNUSED, MAX_SITES,
                              METRICS, MOBILE_UNITS, SELECTED_SITES, SITE_ID,
                              UNAVAILABLE_SITE_IDS, simulate)
from campaigns.lifecycle import OPTIMIZE, ConflictError, next_status
from data.checks import check_fields
from routing.schedule import working_days
from security.security import OWNER

# The settings a scenario can change
CAN_CHANGE = (campaigns_qry.AVAILABLE_DOSES, campaigns_qry.UNIT_IDS,
              campaigns_qry.FIRST_DAY, campaigns_qry.LAST_DAY,
              campaigns_qry.RADIUS_KM, UNAVAILABLE_SITE_IDS)

# Why a scenario's changes are refused
NOT_A_LIST = 'must be a list of site ids'
NOT_CANDIDATES = "has ids that aren't of candidate sites in the county"

# What results keep about each chosen site, so that they still say where to
# go once it's deleted, or has a new id since its source file changed.
SITE_FIELDS = (candidates_qry.NAME, candidates_qry.ADDRESS, dbc.LOCATION)


def optimize_campaign(campaign, db=dbc.SE_DB):
    """
    Run the optimizer on a campaign, given as it was read, save the results
    as its current ones, and return them. Raises ConflictError if its status
    doesn't allow it or it has changed since, and ValueError if the optimizer
    can't use its settings. Either way, nothing is saved.
    """
    next_status(campaign[campaigns_qry.STATUS], OPTIMIZE)  # before the work
    deployment = _run(campaign, {}, is_scenario=False, db=db)
    try:
        campaigns_qry.save_results(campaign, deployment[qry.ID], db=db)
    except ConflictError:
        # only then: after any other error, the campaign may already name it
        qry.delete_deployment(deployment[qry.ID], db=db)
        raise
    return deployment


def simulate_campaign(campaign, changes, db=dbc.SE_DB):
    """
    Run the optimizer on a campaign with some settings changed, any of
    CAN_CHANGE, save the results as a scenario, and return them. If there are
    too many of those, the oldest goes. The campaign stays as it is, whatever
    its status. Raises ValueError, with the reason,
    if a change is invalid, and ConflictError if the campaign was deleted
    meanwhile. Either way, nothing is saved.
    """
    check_fields(changes, (), (), optional=CAN_CHANGE)
    scenario = _run(campaign, changes, is_scenario=True, db=db)
    # Deleting a campaign deletes the scenarios stored by then. This one was
    # stored before looking, so one of the two always deletes it.
    if not campaigns_qry.get_campaign(campaign[campaigns_qry.ID], db=db):
        qry.delete_deployment(scenario[qry.ID], db=db)
        raise ConflictError(campaigns_qry.CHANGED)
    qry.delete_old_scenarios(campaign[campaigns_qry.ID], db=db)
    return scenario


def _run(campaign, changes, is_scenario, db):
    """
    Run the optimizer on a campaign's county, with some settings changed.
    Store what it returns.
    """
    owner = campaign.get(OWNER)
    settings = {**{field: campaign[field] for field in campaigns_qry.SETTINGS},
                UNAVAILABLE_SITE_IDS: [], **changes}
    # before the radius is used to look for sites
    units = campaigns_qry.check_settings(settings, owner, db=db)
    county_fips = settings[campaigns_qry.COUNTY_FIPS]
    candidates = candidates_qry.get_access_candidates(county_fips, owner,
                                                      db=db)
    sites = {site[candidates_qry.ID]: site for site in candidates}
    _check_unavailable(settings[UNAVAILABLE_SITE_IDS], sites)
    # each of them once, however often it was sent
    settings[UNAVAILABLE_SITE_IDS] = list(
        dict.fromkeys(settings[UNAVAILABLE_SITE_IDS]))
    result = simulate(
        campaign,
        areas_qry.get_access_areas(county_fips, db=db),
        # the changed radius can reach sites the campaign's own doesn't
        sites_qry.get_access_providers(
            county_fips, settings[campaigns_qry.RADIUS_KM], owner, db=db),
        candidates, {**settings, **_limits(settings, units)})
    # the optimizer only knows of the doses the units carry
    result[METRICS][DOSES_UNUSED] = (settings[campaigns_qry.AVAILABLE_DOSES]
                                     - result[METRICS][DOSES_ALLOCATED])
    for pick in result[SELECTED_SITES]:
        site = sites[pick[SITE_ID]]
        pick.update({field: site[field] for field in SITE_FIELDS})
    return qry.add_deployment(result, settings, is_scenario, db=db)


def _limits(settings, units):
    """
    What the optimizer can plan with: each unit visits one site on every day
    it works, and together they can't give more doses than they carry.
    """
    visits = sum(len(working_days(unit[units_qry.OPERATING_WINDOW],
                                  settings[campaigns_qry.FIRST_DAY],
                                  settings[campaigns_qry.LAST_DAY]))
                 for unit in units)
    carried = sum(unit[units_qry.DOSE_CAPACITY] for unit in units)
    doses = min(settings[campaigns_qry.AVAILABLE_DOSES], carried)
    return {MAX_SITES: visits, MOBILE_UNITS: len(units),
            campaigns_qry.AVAILABLE_DOSES: doses}


def _check_unavailable(site_ids, sites):
    """
    Raise ValueError, with the reason, unless site_ids is a list of the ids
    of some of sites. The optimizer would ignore any other, or crash.
    """
    if not isinstance(site_ids, list):
        raise ValueError(f'{UNAVAILABLE_SITE_IDS} {NOT_A_LIST}: {site_ids!r}')
    unknown = [site_id for site_id in site_ids
               if not isinstance(site_id, str) or site_id not in sites]
    if unknown:
        raise ValueError(f'{UNAVAILABLE_SITE_IDS} {NOT_CANDIDATES}: {unknown}')
