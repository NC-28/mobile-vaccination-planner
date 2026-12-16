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
from routing.schedule import fits, open_days

NEGATIVE_DOSES = 'A site has a negative number of doses'

# Why no unit visits a site
NO_UNITS = "None of the campaign's mobile units can be sent out"
CLOSED = ('No mobile unit works while this site is open, from the campaign\'s '
          'first day to its last')
NO_DAYS = 'The mobile units that could go to this site have no day left for it'
TOO_FEW_DOSES = ('The mobile units that could go to this site have too few '
                 'doses left')


def assign_sites(units, sites, days):
    """
    Split sites among units, all of which can be sent out, on their working
    days: days has the dates of each unit, by its id.
    A unit can take a site if it has enough doses left, and if it can visit
    that site and the ones it already has each on another day, while they are
    open. The site that the fewest units can take goes first, then the one
    with the most doses, to the unit with the most left to give. Of equals,
    the unit and the site nearest each other go first, counting from where
    the unit was last sent.
    Return the site ids of each unit, by its id, and the reason why no unit
    takes each of the other sites, by its id. order_sites() orders the visits.
    """
    if any(site[DOSES] < 0 for site in sites):
        raise ValueError(NEGATIVE_DOSES)
    doses_left = {unit[ID]: unit[DOSE_CAPACITY] for unit in units}
    last_stop = {unit[ID]: unit[BASE_LOCATION] for unit in units}
    assignments = {unit[ID]: [] for unit in units}
    # the days on which each unit could visit each site
    choices = {unit[ID]: {
        site[SITE_ID]: open_days(days[unit[ID]], unit[OPERATING_WINDOW],
                                 site.get(AVAILABILITY))
        for site in sites} for unit in units}

    def can_take(unit_id, site):
        site_ids = [*assignments[unit_id], site[SITE_ID]]
        return doses_left[unit_id] >= site[DOSES] and fits(
            [choices[unit_id][site_id] for site_id in site_ids], days[unit_id])

    takers = {site[SITE_ID]: {unit[ID] for unit in units
                              if can_take(unit[ID], site)} for site in sites}
    left_over = []
    remaining = {site[SITE_ID]: site for site in sites}
    while remaining:
        ranks = {site_id: (len(takers[site_id]), -site[DOSES])
                 for site_id, site in remaining.items()}
        first = min(ranks.values())
        next_ids = [site_id for site_id in remaining
                    if ranks[site_id] == first]
        pairs = [(unit_id, site_id) for unit_id in doses_left
                 for site_id in next_ids if unit_id in takers[site_id]]
        if not pairs:
            left_over += [remaining.pop(site_id) for site_id in next_ids]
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
        # it has fewer doses and days left now
        for other_id, other in remaining.items():
            if unit_id in takers[other_id] and not can_take(unit_id, other):
                takers[other_id].remove(unit_id)

    def why_not(site):
        doses = [doses_left[unit_id] for unit_id in choices
                 if choices[unit_id][site[SITE_ID]]]
        if not units:
            return NO_UNITS
        if not doses:
            return CLOSED
        # with enough doses, only the days can be missing
        return NO_DAYS if max(doses) >= site[DOSES] else TOO_FEW_DOSES
    return assignments, {site[SITE_ID]: why_not(site) for site in left_over}
