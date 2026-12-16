"""
Which of the chosen sites each mobile unit visits.

Units are as mobile_units/query.py returns them, and sites as a deployment
has them. It doesn't have their opening hours, so whoever calls this adds them,
as AVAILABILITY. docs/routing.md explains the rules.
"""
from access.optimizer import DOSES, SITE_ID
from candidate_sites.query import AVAILABILITY
from data.db_connect import LOCATION
from geo.distance import distance_km
from mobile_units.query import (BASE_LOCATION, DOSE_CAPACITY, ID,
                                OPERATING_WINDOW)
from routing.schedule import shared_hours

NEGATIVE_DOSES = 'A site has a negative number of doses'

# Why no unit visits a site
NO_UNITS = 'No mobile unit is active'
CLOSED = 'The mobile units sent out never work while this site is open'
TOO_FEW_DOSES = ('The mobile units that could go to this site have too few '
                 'doses left')


def assign_sites(units, sites):
    """
    Split sites among units, all of which can be sent out.
    A unit can take a site if it works at some time the site is open and has
    enough doses left. The site that the fewest units can take goes first,
    then the one with the most doses, to the unit with the most left to give.
    Of equals, the unit and the site nearest each other go first, counting
    from where the unit was last sent.
    Return the site ids of each unit, by its id, and the reason why no unit
    takes each of the other sites, by its id. order_sites() orders the visits.
    """
    if any(site[DOSES] < 0 for site in sites):
        raise ValueError(NEGATIVE_DOSES)
    doses_left = {unit[ID]: unit[DOSE_CAPACITY] for unit in units}
    last_stop = {unit[ID]: unit[BASE_LOCATION] for unit in units}
    assignments = {unit[ID]: [] for unit in units}
    unassigned = {}
    works_then = {site[SITE_ID]: {
        unit[ID] for unit in units
        if shared_hours(unit[OPERATING_WINDOW], site.get(AVAILABILITY))}
        for site in sites}
    remaining = {site[SITE_ID]: site for site in sites}
    while remaining:
        # counted again each time, as the units run out of doses
        can_take = {site_id: {unit_id for unit_id in works_then[site_id]
                              if doses_left[unit_id] >= site[DOSES]}
                    for site_id, site in remaining.items()}
        ranks = {site_id: (len(can_take[site_id]), -site[DOSES])
                 for site_id, site in remaining.items()}
        first = min(ranks.values())
        next_ids = [site_id for site_id in remaining
                    if ranks[site_id] == first]
        pairs = [(unit_id, site_id) for unit_id in doses_left
                 for site_id in next_ids if unit_id in can_take[site_id]]
        if not pairs:
            for site_id in next_ids:
                unassigned[site_id] = _why_not(units, works_then[site_id])
                del remaining[site_id]
            continue
        most = max(doses_left[unit_id] for unit_id, _ in pairs)
        unit_id, site_id = min(
            (pair for pair in pairs if doses_left[pair[0]] == most),
            key=lambda pair: distance_km(last_stop[pair[0]],
                                         remaining[pair[1]][LOCATION]))
        site = remaining.pop(site_id)
        assignments[unit_id].append(site_id)
        doses_left[unit_id] -= site[DOSES]
        last_stop[unit_id] = site[LOCATION]
    return assignments, unassigned


def _why_not(units, works_then):
    """Why none of units takes a site when these work while it's open."""
    if not units:
        return NO_UNITS
    return TOO_FEW_DOSES if works_then else CLOSED
