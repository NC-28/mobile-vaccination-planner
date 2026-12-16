"""
When a mobile unit visits each of its sites: one site a day, on the days it
works, while the site is open. Hours are {days, start, end}, as checked by
data/checks.py. docs/routing.md explains the rules.
"""
from datetime import date, timedelta

from access.optimizer import SITE_ID
from data.checks import DAYS, END, START, WEEK

# When a visit is. Campaigns have no start date, so weeks are counted from 1.
VISIT_WEEK = 'week'
VISIT_DAY = 'day'


def working_days(window, first_day, last_day):
    """
    Return the dates on which a unit that works in this window can go out,
    from first_day to last_day, both given as text like 2027-01-11.
    """
    first, last = date.fromisoformat(first_day), date.fromisoformat(last_day)
    days = (first + timedelta(n) for n in range((last - first).days + 1))
    return [day for day in days if WEEK[day.weekday()] in window[DAYS]]


def shared_hours(window, hours):
    """
    Return the hours a unit, which works in this window, could spend at a
    site that's open in these hours, or None if it's never open then. A site
    without hours (None) is always open.
    """
    if hours is None:
        return window
    days = [day for day in window[DAYS] if day in hours[DAYS]]
    start = max(window[START], hours[START])
    end = min(window[END], hours[END])
    if not days or start >= end:
        return None
    return {DAYS: days, START: start, END: end}


def schedule_visits(route, window, hours):
    """
    Return the visits of a unit that works in this window, in order, each
    with its site's id, week, day, start and end. On every day it works, it
    goes to the first site left in route that's open that day, so a closed
    one waits. route has the site ids in order, and hours each site's by its
    id. The unit and every site must share some hours: see assign_sites().
    """
    shared = {site_id: shared_hours(window, hours.get(site_id))
              for site_id in route}
    waiting = list(route)
    visits = []
    week = 1
    while waiting:
        for day in WEEK:
            open_today = [site_id for site_id in waiting
                          if day in shared[site_id][DAYS]]
            if open_today:
                site_id = open_today[0]
                waiting.remove(site_id)
                visits.append({SITE_ID: site_id, VISIT_WEEK: week,
                               VISIT_DAY: day, START: shared[site_id][START],
                               END: shared[site_id][END]})
        week += 1
    return visits
