"""
Tests for scheduling visits. The random ones compare the results with every
day and hour worked out one by one, and with trying every way there is.
"""
import random
from datetime import date, timedelta

from access.optimizer import SITE_ID
from data.checks import DAYS, END, START, WEEK
from routing.schedule import (VISIT_DATE, fits, open_days, schedule_visits,
                              shared_hours, working_days)

SITE_A = "site-a"
SITE_B = "site-b"
SITE_C = "site-c"
WEEKDAYS = {DAYS: list(WEEK[:5]), START: "09:00", END: "17:00"}
# The Monday to Friday that the fixed tests are in
MON, TUE, WED, THU, FRI = (date(2027, 1, day) for day in range(11, 16))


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


def visit(site_id, day, hours):
    return {SITE_ID: site_id, VISIT_DATE: str(day),
            START: hours[START], END: hours[END]}


def can_place(choices):
    """Whether each choice can have another day, by trying every way."""
    if not choices:
        return True
    first, *others = choices
    return any(can_place([[day for day in other if day != taken]
                          for other in others]) for taken in first)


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


def test_open_days():
    """Those on which the two windows share an hour."""
    rng = random.Random(4)
    for _ in range(2000):
        window = random_hours(rng)
        hours = rng.choice((None, random_hours(rng)))
        days = working_days(window, str(MON), str(MON + timedelta(13)))
        shared = every_hour(window) & every_hour(hours or window)
        assert open_days(days, window, hours) == [
            day for day in days if f'{day:%a}' in {on for on, _ in shared}]


def test_fits():
    rng = random.Random(5)
    fitting = 0
    for _ in range(5000):
        days = [MON + timedelta(n) for n in range(rng.randint(0, 5))]
        choices = [rng.sample(days, rng.randint(0, len(days)))
                   for _ in range(rng.randint(0, 5))]
        assert fits(choices, days) == can_place(choices)
        fitting += fits(choices, days)
    assert 0 < fitting < 5000


def test_one_site_a_day_in_the_order_of_the_route():
    """On the days the unit works, from the first one."""
    window = {DAYS: ["Thu", "Tue"], START: "08:30", END: "12:00"}
    days = working_days(window, str(MON), "2027-01-31")
    assert schedule_visits([SITE_B, SITE_A, SITE_C], window, {}, days) == [
        visit(SITE_B, TUE, window), visit(SITE_A, THU, window),
        visit(SITE_C, TUE + timedelta(7), window)]


def test_a_closed_site_waits():
    """The next one in the route that's open goes first."""
    hours = {SITE_A: {DAYS: ["Wed", "Sat"], START: "10:00", END: "20:00"},
             SITE_B: None}
    route = [SITE_A, SITE_B, SITE_C]
    days = [MON, TUE, WED, THU, FRI]
    assert schedule_visits(route, WEEKDAYS, hours, days) == [
        visit(SITE_B, MON, WEEKDAYS), visit(SITE_C, TUE, WEEKDAYS),
        visit(SITE_A, WED, {START: "10:00", END: "17:00"})]


def test_a_site_that_can_wait_lets_another_go_first():
    """A is nearer, but after Monday, B would be closed until the end."""
    monday = {**WEEKDAYS, DAYS: ["Mon"]}
    assert schedule_visits([SITE_A, SITE_B], WEEKDAYS, {SITE_B: monday},
                           [MON, TUE]) == [
        visit(SITE_B, MON, WEEKDAYS), visit(SITE_A, TUE, WEEKDAYS)]


def test_no_sites():
    assert schedule_visits([], WEEKDAYS, {}, [MON]) == []


def test_every_day_is_used_as_the_rules_say():
    """
    Walk through the days: on each, the unit is at the first site left that's
    open and doesn't cost another one its visit, and it's only idle if none is
    open. In the end, every site has had its visit.
    """
    rng = random.Random(2)
    checked = 0
    for _ in range(4000):
        window = random_hours(rng)
        days = working_days(window, str(MON),
                            str(MON + timedelta(rng.randint(0, 13))))
        hours = {f"site-{i}": rng.choice((None, random_hours(rng)))
                 for i in range(rng.randint(0, 5))}

        def choices(site_ids, from_day):
            return [[day for day in open_days(days, window, hours[site_id])
                     if day >= from_day] for site_id in site_ids]
        route = list(hours)
        if not can_place(choices(route, MON)):
            continue  # assign_sites() never gives a unit such sites
        left, expected = list(route), []
        for day in days:
            open_today = [site_id for site_id in left
                          if day in open_days(days, window, hours[site_id])]
            first = next((site_id for site_id in open_today if can_place(
                choices([other for other in left if other != site_id],
                        day + timedelta(1)))), None)
            assert first or not open_today
            if first:
                left.remove(first)
                shared = sorted(hour for on, hour in every_hour(window)
                                & every_hour(hours[first] or window)
                                if on == f"{day:%a}")
                expected.append(visit(first, day, {
                    START: f"{shared[0]:02}:00",
                    END: f"{shared[-1] + 1:02}:00"}))
        assert not left
        assert schedule_visits(route, window, hours, days) == expected
        checked += len(route) > 1
    assert checked > 500
