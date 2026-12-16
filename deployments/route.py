"""
Works out which mobile unit visits each site of a deployment, and when. It
isn't saved: the sites and doses are the deployment's, but the units and the
sites' opening hours are as they are now, so a unit that breaks down shows at
once. docs/routing.md explains the rules.
"""
import campaigns.query as campaigns_qry
import candidate_sites.query as candidates_qry
import data.db_connect as dbc
import deployments.query as qry
import mobile_units.query as units_qry
from access.optimizer import DOSES, SELECTED_SITES, SITE_ID
from geo.distance import distance_km
from routing.route_planner import order_sites
from routing.schedule import schedule_visits, working_days
from routing.unit_assignment import assign_sites

DEPLOYMENT_ID = 'deployment_id'
ROUTES = 'routes'
UNASSIGNED = 'unassigned'
UNIT = 'unit'
VISITS = 'visits'
DISTANCE_KM = 'distance_km'
REASON = 'reason'


def plan_route(deployment, owner=None, db=dbc.SE_DB):
    """
    Return the route of each unit that a deployment, results or a scenario of
    the owner's campaign, sends out, and the sites that none of them visits,
    each with the reason.
    A unit that was deleted or broke down since stays home. A site that was
    deleted since is visited, as one without opening hours.
    """
    chosen, settings = deployment[SELECTED_SITES], deployment[qry.SETTINGS]
    hours = candidates_qry.get_hours([site[SITE_ID] for site in chosen],
                                     db=db)
    active = {unit[units_qry.ID]: unit
              for unit in units_qry.get_units(owner, db=db)
              if unit[units_qry.ACTIVE]}
    # in the order of the settings, so equal units always get the same sites
    units = [active[unit_id] for unit_id in settings[campaigns_qry.UNIT_IDS]
             if unit_id in active]
    days = {unit[units_qry.ID]: working_days(
        unit[units_qry.OPERATING_WINDOW], settings[campaigns_qry.FIRST_DAY],
        settings[campaigns_qry.LAST_DAY]) for unit in units}
    assignments, reasons = assign_sites(units, [
        {**site, candidates_qry.AVAILABILITY: hours.get(site[SITE_ID])}
        for site in chosen], days)
    sites = {site[SITE_ID]: site for site in chosen}
    return {
        DEPLOYMENT_ID: deployment[qry.ID],
        ROUTES: [_route(unit, {site_id: sites[site_id] for site_id
                               in assignments[unit[units_qry.ID]]},
                        hours, days[unit[units_qry.ID]]) for unit in units],
        UNASSIGNED: [{**site, REASON: reasons[site[SITE_ID]]}
                     for site in chosen if site[SITE_ID] in reasons],
    }


def _route(unit, sites, hours, days):
    """A unit's visits on these days to its sites, given by id, in order."""
    here = unit[units_qry.BASE_LOCATION]
    order = order_sites(here, {site_id: site[dbc.LOCATION]
                               for site_id, site in sites.items()})
    visits, total_km = [], 0
    for visit in schedule_visits(order, unit[units_qry.OPERATING_WINDOW],
                                 hours, days):
        site = sites[visit[SITE_ID]]
        km = distance_km(here, site[dbc.LOCATION])
        visits.append({**site, **visit, DISTANCE_KM: round(km, 3)})
        total_km += km
        here = site[dbc.LOCATION]
    return {
        UNIT: unit,
        DOSES: sum(site[DOSES] for site in sites.values()),
        DISTANCE_KM: round(total_km, 3),
        VISITS: visits,
    }
