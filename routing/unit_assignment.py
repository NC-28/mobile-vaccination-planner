"""
Which mobile units go out, and which of the chosen sites each one visits.

Units are as mobile_units/query.py returns them, and sites as a deployment
has them: both need an id, a location and doses. docs/routing.md explains
the rules.
"""
from access.optimizer import DOSES, SITE_ID
from data.db_connect import LOCATION
from geo.distance import distance_km
from mobile_units.query import ACTIVE, BASE_LOCATION, DOSE_CAPACITY, ID

NEGATIVE_DOSES = 'A site has a negative number of doses'


def choose_units(units, count, sites):
    """
    Return the units to send to sites: up to count of the active ones, those
    that carry the most doses first, and of equals, those based nearest to a
    site. The id settles any tie left, whatever order the units come in.
    """
    def rank(unit):
        nearest = min((distance_km(unit[BASE_LOCATION], site[LOCATION])
                       for site in sites), default=0)
        return -unit[DOSE_CAPACITY], nearest, unit[ID]
    return sorted((unit for unit in units if unit[ACTIVE]), key=rank)[:count]


def assign_sites(units, sites):
    """
    Split sites among units, all of which can be sent: see choose_units().
    The site with the most doses goes first, to the unit with the most left
    to give. Of equals, the unit and the site nearest each other go first,
    counting from where the unit was last sent.
    Return the site ids of each unit, by its id, and those of the sites that
    no unit has enough left for. order_sites() orders the visits.
    """
    if any(site[DOSES] < 0 for site in sites):
        raise ValueError(NEGATIVE_DOSES)
    doses_left = {unit[ID]: unit[DOSE_CAPACITY] for unit in units}
    last_stop = {unit[ID]: unit[BASE_LOCATION] for unit in units}
    assignments = {unit[ID]: [] for unit in units}
    unassigned = []
    remaining = {site[SITE_ID]: site for site in sites}
    while remaining:
        doses = max(site[DOSES] for site in remaining.values())
        largest = [site for site in remaining.values()
                   if site[DOSES] == doses]
        most = max(doses_left.values(), default=0)
        pairs = [(unit_id, site) for unit_id, left in doses_left.items()
                 if left == most >= doses for site in largest]
        if not pairs:
            for site in largest:
                unassigned.append(site[SITE_ID])
                del remaining[site[SITE_ID]]
            continue
        unit_id, site = min(pairs, key=lambda pair: distance_km(
            last_stop[pair[0]], pair[1][LOCATION]))
        assignments[unit_id].append(site[SITE_ID])
        doses_left[unit_id] -= doses
        last_stop[unit_id] = site[LOCATION]
        del remaining[site[SITE_ID]]
    return assignments, unassigned
