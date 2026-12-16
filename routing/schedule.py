"""
When a mobile unit visits each of its sites: one site a day, on the days it
works during the campaign, while the site is open. Hours are {days, start,
end}, as checked by data/checks.py. docs/routing.md explains the rules.
"""
from datetime import date, timedelta

from access.optimizer import SITE_ID
from data.checks import DAYS, END, START, WEEK

VISIT_DATE = 'date'  # the day of a visit, as text like 2027-01-11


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


def open_days(days, window, hours):
    """
    Return those of days, the working days of a unit that works in this
    window, on which it could visit a site that's open in these hours.
    """
    shared = shared_hours(window, hours)
    return [day for day in days
            if shared and WEEK[day.weekday()] in shared[DAYS]]


def fits(choices, days):
    """
    Whether a unit can visit every one of some sites, each on another day.
    choices has, for each site, those of days on which it could.
    """
    if len(choices) > len(days):
        return False
    site_on = {}  # the number of the site that each day is for

    def find_day(site, tried):
        for day in choices[site]:
            if day not in tried:
                tried.add(day)
                # a free day, or one whose site can go on another
                if day not in site_on or find_day(site_on[day], tried):
                    site_on[day] = site
                    return True
        return False
    # sites that are open every day can have the days the others leave
    return all(find_day(site, set()) for site in range(len(choices))
               if len(choices[site]) < len(days))


def schedule_visits(route, window, hours, days):
    """
    Return the visits of a unit that works in this window on these days, in
    order, each with its site's id, date, start and end. On every day, it goes
    to the first site left in route that's open, unless that would leave
    another one without a day. route has the site ids in order, and hours each
    site's by its id. All of them have to fit: see assign_sites().
    """
    shared = {site_id: shared_hours(window, hours.get(site_id))
              for site_id in route}
    choices = {site_id: open_days(days, window, hours.get(site_id))
               for site_id in route}
    waiting = list(route)
    visits = []
    for number, day in enumerate(days):
        later = days[number + 1:]
        open_now = [site_id for site_id in waiting if day in choices[site_id]]
        for site_id in open_now:
            others = [[other_day for other_day in choices[other]
                       if other_day > day]
                      for other in waiting if other != site_id]
            if fits(others, later):
                waiting.remove(site_id)
                visits.append({SITE_ID: site_id, VISIT_DATE: day.isoformat(),
                               START: shared[site_id][START],
                               END: shared[site_id][END]})
                break
    return visits
