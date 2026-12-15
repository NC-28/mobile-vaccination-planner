"""
Runs the optimizer on stored campaigns, with the areas and sites in MongoDB,
and saves what it recommends.
"""
import areas.query as areas_qry
import campaigns.query as campaigns_qry
import candidate_sites.query as candidates_qry
import data.db_connect as dbc
import deployments.query as qry
import vaccination_sites.query as sites_qry
from access.optimizer import SELECTED_SITES, SITE_ID, optimize
from campaigns.lifecycle import OPTIMIZE, ConflictError, next_status

# What results keep about each chosen site, so that they still say where to
# go once it's deleted, or reloaded with a new id.
SITE_FIELDS = (candidates_qry.NAME, candidates_qry.ADDRESS, dbc.LOCATION)


def optimize_campaign(campaign, db=dbc.SE_DB):
    """
    Run the optimizer on a campaign, given as it was read, save the results
    as its current ones, and return them. Raises ConflictError if its status
    doesn't allow it or it has changed since, and ValueError if the optimizer
    can't use its settings. Either way, nothing is saved.
    """
    next_status(campaign[campaigns_qry.STATUS], OPTIMIZE)  # before the work
    deployment = _run(campaign, db)
    try:
        campaigns_qry.save_results(campaign, deployment[qry.ID], db=db)
    except ConflictError:
        # only then: after any other error, the campaign may already name it
        qry.delete_deployment(deployment[qry.ID], db=db)
        raise
    return deployment


def _run(campaign, db):
    """Run the optimizer on a campaign's county. Store what it returns."""
    settings = {field: campaign[field] for field in campaigns_qry.SETTINGS}
    # before the radius is used to look for sites
    campaigns_qry.check_settings(settings, db=db)
    county_fips = settings[campaigns_qry.COUNTY_FIPS]
    candidates = candidates_qry.get_access_candidates(county_fips, db=db)
    result = optimize(
        campaign,
        areas_qry.get_access_areas(county_fips, db=db),
        sites_qry.get_access_providers(
            county_fips, settings[campaigns_qry.RADIUS_KM], db=db),
        candidates)
    sites = {site[candidates_qry.ID]: site for site in candidates}
    for pick in result[SELECTED_SITES]:
        site = sites[pick[SITE_ID]]
        pick.update({field: site[field] for field in SITE_FIELDS})
    return qry.add_deployment(result, settings, is_scenario=False, db=db)
