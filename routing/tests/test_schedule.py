"""
Tests for scheduling visits. The random ones compare the results with every
day and hour worked out one by one.
"""
import random
from datetime import date, timedelta

from access.optimizer import SITE_ID
from data.checks import DAYS, END, START, WEEK
from routing.schedule import (VISIT_DAY, VISIT_WEEK, schedule_visits,
                              shared_hours, working_days)

SITE_A = "site-a"
SITE_B = "site-b"
SITE_C = "site-c"
WEEKDAYS = {DAYS: list(WEEK[:5]), START: "09:00", END: "17:00"}


def random_hours(rng):
    start, end = sorted(rng.sample(range(24), 2))
    return {DAYS: rng.sample(WEEK, rng.randint(1, 7)),
            START: f"{start:02}:00", END: f"{end:02}:00"}


def every_hour(hours):
    """Each (day, hour) these hours cover. None of them, for None."""
    if hours is None:
        return set()
    start, end = int(hours[START][:2]), int(hours[END][:2])
    return {(day, hour) for day in hours[DAYS] for hour in range(start, end)}


def visit(site_id, week, day, hours):
    return {SITE_ID: site_id, VISIT_WEEK: week, VISIT_DAY: day,
            START: hours[START], END: hours[END]}


def test_working_days():
    """Over weeks, the new year and a leap day, the last day included."""
    rng = random.Random(3)
    new_year = date(2028, 1, 1)
    for _ in range(2000):
        window = random_hours(rng)
        first = new_year + timedelta(rng.randint(-400, 400))
        length = rng.choice((1, 2, 7, 30, 367))
        days = [first + timedelta(n) for n in range(length)]
        assert working_days(window, str(first), str(days[-1])) == [
            day for day in days if f'{day:%a}' in window[DAYS]]


def test_shared_hours():
    rng = random.Random(1)
    none_shared = 0
    for _ in range(5000):
        window, hours = random_hours(rng), random_hours(rng)
        shared = shared_hours(window, hours)
        assert every_hour(shared) == every_hour(window) & every_hour(hours)
        # None rather than hours that are empty
        assert (shared is None) == (not every_hour(shared))
        none_shared += shared is None
    assert 0 < none_shared < 5000


def test_hours_that_only_touch():
    """The site closes just as the unit starts, or opens as it stops."""
    for start, end in (("06:00", "09:00"), ("17:00", "20:00")):
        hours = {**WEEKDAYS, START: start, END: end}
        assert shared_hours(WEEKDAYS, hours) is None


def test_a_site_without_hours_is_always_open():
    assert shared_hours(WEEKDAYS, None) == WEEKDAYS


def test_one_site_a_day_in_the_order_of_the_route():
    """On the days the unit works, whatever order they're given in."""
    window = {DAYS: ["Thu", "Tue"], START: "08:30", END: "12:00"}
    route = [SITE_B, SITE_A, SITE_C]
    assert schedule_visits(route, window, {}) == [
        visit(SITE_B, 1, "Tue", window), visit(SITE_A, 1, "Thu", window),
        visit(SITE_C, 2, "Tue", window)]


def test_a_closed_site_waits():
    """The next one in the route that's open goes first."""
    hours = {SITE_A: {DAYS: ["Wed", "Sat"], START: "10:00", END: "20:00"},
             SITE_B: None}
    route = [SITE_A, SITE_B, SITE_C]
    assert schedule_visits(route, WEEKDAYS, hours) == [
        visit(SITE_B, 1, "Mon", WEEKDAYS), visit(SITE_C, 1, "Tue", WEEKDAYS),
        visit(SITE_A, 1, "Wed", {START: "10:00", END: "17:00"})]


def test_no_sites():
    assert schedule_visits([], WEEKDAYS, {}) == []


def test_every_day_is_used_as_the_rules_say():
    """
    Walk through the weeks: on each day the unit works, it's at the first
    site left that's open then, and it's only idle if none is.
    """
    rng = random.Random(2)
    for _ in range(2000):
        window = random_hours(rng)
        hours = {f"site-{i}": rng.choice((None, random_hours(rng)))
                 for i in range(rng.randint(0, 8))}
        route = [site_id for site_id, open_hours in hours.items()
                 if open_hours is None
                 or every_hour(window) & every_hour(open_hours)]
        visits = schedule_visits(route, window, hours)
        left, expected, week = list(route), [], 1
        while left:
            for day in WEEK:
                today = {site_id: sorted(
                    hour for on, hour in every_hour(window)
                    & every_hour(hours[site_id] or window) if on == day)
                    for site_id in left}
                first = next((site_id for site_id in left if today[site_id]),
                             None)
                if first:
                    left.remove(first)
                    expected.append(visit(first, week, day, {
                        START: f"{today[first][0]:02}:00",
                        END: f"{today[first][-1] + 1:02}:00"}))
            week += 1
        assert visits == expected
