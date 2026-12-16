import copy
import random
from collections import Counter
from datetime import date, timedelta

import pytest

from access.optimizer import DOSES, SITE_ID
from candidate_sites.query import AVAILABILITY
from data.checks import DAYS, END, START, WEEK
from data.db_connect import LOCATION
from geo.points import make_point
from mobile_units.query import (BASE_LOCATION, DOSE_CAPACITY, ID, NAME,
                                OPERATING_WINDOW)
from routing.schedule import open_days, working_days
from routing.unit_assignment import (CLOSED, NO_DAYS, NO_UNITS, TOO_FEW_DOSES,
                                     assign_sites)

# Van ids
VAN_1 = "van-1"
VAN_2 = "van-2"
VAN_3 = "van-3"

# Site ids
SITE_A = "site-a"
SITE_B = "site-b"
SITE_C = "site-c"
SITE_D = "site-d"

# Dose amounts
VAN_1_CAPACITY = 100
VAN_2_CAPACITY = 50

SITE_A_DOSES = 80
SITE_B_DOSES = 40
SITE_C_DOSES = 10

TOO_MANY_DOSES = 101

WEEKDAYS = {DAYS: list(WEEK[:5]), START: "09:00", END: "17:00"}
SATURDAY = {DAYS: ["Sat"], START: "10:00", END: "14:00"}

MONDAY = date(2027, 1, 11)


def east(degrees):
    """A point this far east of Binghamton."""
    return make_point(42, degrees - 76)


def van(unit_id, capacity, base=0, works=WEEKDAYS):
    """They all have the same name, since only the id tells units apart."""
    return {ID: unit_id, NAME: "Van", DOSE_CAPACITY: capacity,
            OPERATING_WINDOW: works, BASE_LOCATION: east(base)}


def site(site_id, doses, where=0, **hours):
    """With opening hours only if they're given, as AVAILABILITY."""
    return {SITE_ID: site_id, "name": "Town Hall", DOSES: doses,
            LOCATION: east(where), **hours}


def days_of(units, length):
    """Each van's working days in a campaign this many days long."""
    last = MONDAY + timedelta(length - 1)
    return {unit[ID]: working_days(unit[OPERATING_WINDOW], str(MONDAY),
                                   str(last)) for unit in units}


def split(units, sites, length=28):
    """Split sites among vans that have enough days, unless it's told."""
    return assign_sites(units, sites, days_of(units, length))


@pytest.fixture
def sample_units():
    # creates new list of vans for each test where necessary
    return [
        van(VAN_1, VAN_1_CAPACITY),
        van(VAN_2, VAN_2_CAPACITY),
    ]


def test_assign_at_capacity(sample_units):
    # every site fits in some van
    sites = [
        site(SITE_A, SITE_A_DOSES),
        site(SITE_B, SITE_B_DOSES),
        site(SITE_C, SITE_C_DOSES)
    ]

    assignments, unassigned = split(sample_units, sites)

    assert assignments == {
        VAN_1: [SITE_A, SITE_C],
        VAN_2: [SITE_B]
    }
    assert unassigned == {}


def test_site_too_big(sample_units):
    # 101 doses is more than the biggest van (100)
    assignments, unassigned = split(
        sample_units, [site(SITE_A, TOO_MANY_DOSES)]
    )

    assert assignments == {
        VAN_1: [],
        VAN_2: []
    }
    assert unassigned == {SITE_A: TOO_FEW_DOSES}


def test_exact_fit_is_allowed(sample_units):
    # a site needing exactly the van's capacity still fits
    assignments, unassigned = split(
        sample_units, [site(SITE_A, VAN_1_CAPACITY)]
    )

    assert assignments == {
        VAN_1: [SITE_A],
        VAN_2: []
    }
    assert unassigned == {}


def test_zero_dose_site(sample_units):
    # a site that needs 0 doses should still be assigned
    assignments, unassigned = split(sample_units, [site(SITE_A, 0)])

    assert assignments == {
        VAN_1: [SITE_A],
        VAN_2: []
    }
    assert unassigned == {}


@pytest.mark.parametrize("doses", [SITE_A_DOSES, 0])
def test_no_units_at_all(doses):
    # an empty van list means every site is unassigned
    assignments, unassigned = split([], [site(SITE_A, doses)])

    assert assignments == {}
    assert unassigned == {SITE_A: NO_UNITS}


def test_negative_doses(sample_units):
    # they would give a van more than it can carry
    sites = [site(SITE_A, VAN_1_CAPACITY), site(SITE_B, -1)]
    with pytest.raises(ValueError):
        split(sample_units, sites)


def test_no_sites(sample_units):
    # nothing to assign, so each van gets an empty list
    assignments, unassigned = split(sample_units, [])

    assert assignments == {
        VAN_1: [],
        VAN_2: []
    }
    assert unassigned == {}


def test_tied_vans_first_van_wins():
    # two vans with equal room: the first one listed gets the first site
    units = [van(VAN_1, VAN_1_CAPACITY), van(VAN_2, VAN_1_CAPACITY)]
    sites = [site(SITE_A, SITE_C_DOSES), site(SITE_B, SITE_C_DOSES)]

    assignments, unassigned = split(units, sites)

    assert assignments == {
        VAN_1: [SITE_A],
        VAN_2: [SITE_B]
    }
    assert unassigned == {}


def test_assignment_when_larger_site_comes_last():
    units = [van(VAN_1, VAN_1_CAPACITY), van(VAN_2, 90)]
    sites = [site(SITE_A, 90), site(SITE_B, VAN_1_CAPACITY)]

    assignments, unassigned = split(units, sites)

    assert assignments == {
        VAN_1: [SITE_B],
        VAN_2: [SITE_A]
    }
    assert unassigned == {}


def test_the_van_with_the_most_left_goes_however_far():
    units = [van(VAN_1, 100, base=0), van(VAN_2, 200, base=5)]
    assignments, _ = split(units, [site(SITE_A, 50, where=0)])
    assert assignments == {VAN_1: [], VAN_2: [SITE_A]}


def test_equal_vans_and_sites_go_by_distance():
    """
    Counting from where each van was last sent: after A, van 1 is nearer to
    C than van 2 is, although van 2's base is nearer to it than van 1's.
    """
    units = [van(VAN_1, 100, base=0), van(VAN_2, 100, base=10)]
    sites = [site(SITE_D, 50, where=16), site(SITE_C, 50, where=6),
             site(SITE_B, 50, where=10.5), site(SITE_A, 50, where=5)]
    assignments, unassigned = split(units, sites)
    assert assignments == {VAN_1: [SITE_A, SITE_C], VAN_2: [SITE_B, SITE_D]}
    assert unassigned == {}


def test_only_a_van_that_works_while_the_site_is_open():
    """Even if another has more doses and is nearer."""
    units = [van(VAN_1, 500), van(VAN_2, 100, base=5, works=SATURDAY)]
    sites = [site(SITE_A, 50, **{AVAILABILITY: SATURDAY})]
    assert split(units, sites) == ({VAN_1: [], VAN_2: [SITE_A]}, {})


def test_a_site_open_when_no_van_works():
    sites = [site(SITE_A, 50, **{AVAILABILITY: SATURDAY}),
             site(SITE_B, 50, **{AVAILABILITY: None})]  # None: no hours
    assignments, unassigned = split([van(VAN_1, 100)], sites)
    assert assignments == {VAN_1: [SITE_B]}
    assert unassigned == {SITE_A: CLOSED}


def test_the_site_the_fewest_vans_can_take_goes_first():
    """
    Both fit only like this. A is bigger, listed first and nearer to van 1,
    but van 1 is the only one that works while B is open.
    """
    units = [van(VAN_1, 100, works=SATURDAY), van(VAN_2, 100, base=5)]
    sites = [site(SITE_A, 100), site(SITE_B, 90, where=3,
                                     **{AVAILABILITY: SATURDAY})]
    assert split(units, sites) == (
        {VAN_1: [SITE_B], VAN_2: [SITE_A]}, {})


def test_who_can_take_a_site_is_counted_again():
    """
    At first, two vans can take each site. Once van 3 has gone to C, only
    van 2 can take B, so B goes before A, which van 1 can take too.
    """
    def open_on(*days):
        return {**WEEKDAYS, DAYS: list(days)}
    units = [van(VAN_1, 100, base=9, works=open_on("Mon")),
             van(VAN_2, 100, base=1, works=open_on("Mon", "Tue")),
             van(VAN_3, 100, works=open_on("Tue", "Wed")),
             van("van-4", 100, base=9, works=open_on("Wed"))]
    sites = [site(SITE_A, 100, where=1.5, **{AVAILABILITY: open_on("Mon")}),
             site(SITE_B, 100, where=5, **{AVAILABILITY: open_on("Tue")}),
             site(SITE_C, 100, **{AVAILABILITY: open_on("Wed")})]
    assert split(units, sites) == (
        {VAN_1: [SITE_A], VAN_2: [SITE_B], VAN_3: [SITE_C], "van-4": []}, {})


def test_a_van_too_small_for_a_site_cannot_take_it():
    """
    Both fit only like this. Three vans work while B is open and two while A
    is, but only van 1 carries enough for B, so B goes first.
    """
    units = [van(VAN_1, 500), van(VAN_2, 100),
             van(VAN_3, 100, works=SATURDAY)]
    sites = [site(SITE_A, 100, **{AVAILABILITY: WEEKDAYS}),
             site(SITE_B, 500)]
    assert split(units, sites) == (
        {VAN_1: [SITE_B], VAN_2: [SITE_A], VAN_3: []}, {})


def test_of_sites_as_many_vans_can_take_the_largest_goes_first():
    """All three fit only like this, and either van can take any of them."""
    units = [van(VAN_1, 100), van(VAN_2, 100)]
    sites = [site(SITE_A, 30), site(SITE_B, 70), site(SITE_C, 100)]
    assert split(units, sites) == (
        {VAN_1: [SITE_C], VAN_2: [SITE_B, SITE_A]}, {})


def test_no_more_sites_than_days():
    """
    The first van carries enough for four of them, but each has two days. It
    gets only two, and the others can take the rest.
    """
    units = [van(VAN_1, 1000), van(VAN_2, 500), van(VAN_3, 500)]
    sites = [site(f"site-{i}", 250, where=i) for i in range(6)]
    assignments, unassigned = split(units, sites, length=2)
    assert [len(ids) for ids in assignments.values()] == [2, 2, 2]
    assert unassigned == {}


def test_a_van_without_a_day_left():
    """It still has the doses, so one more day would be enough."""
    sites = [site(SITE_A, 50), site(SITE_B, 50, where=1), site(SITE_C, 200)]
    units = [van(VAN_1, 1000)]
    assert split(units, sites, length=2) == (
        {VAN_1: [SITE_C, SITE_A]}, {SITE_B: NO_DAYS})
    assert split(units, sites, length=3)[1] == {}


def test_two_sites_that_are_only_open_on_the_same_day():
    """Van 1 has days enough, but can't be at both on that Monday."""
    monday = {AVAILABILITY: {**WEEKDAYS, DAYS: ["Mon"]}}
    sites = [site(SITE_A, 50, **monday), site(SITE_B, 50, where=1, **monday)]
    units = [van(VAN_1, 1000), van(VAN_2, 100, base=9)]
    assert split(units[:1], sites, length=5) == (
        {VAN_1: [SITE_A]}, {SITE_B: NO_DAYS})
    # another van goes to one, although it has fewer doses left to give
    assert split(units, sites, length=5) == (
        {VAN_1: [SITE_A], VAN_2: [SITE_B]}, {})


def test_a_site_that_opens_after_the_last_day():
    saturday = [site(SITE_A, 50, **{AVAILABILITY: SATURDAY})]
    every_day = [van(VAN_1, 100, works={**WEEKDAYS, DAYS: list(WEEK)})]
    assert split(every_day, saturday, length=5) == (
        {VAN_1: []}, {SITE_A: CLOSED})
    assert split(every_day, saturday, length=6) == ({VAN_1: [SITE_A]}, {})


def test_a_van_that_never_works_in_the_campaign():
    units = [van(VAN_1, 500, works=SATURDAY), van(VAN_2, 100)]
    sites = [site(SITE_A, 50)]
    assert split(units, sites, length=5) == ({VAN_1: [], VAN_2: [SITE_A]}, {})
    assert split(units[:1], sites, length=5) == ({VAN_1: []}, {SITE_A: CLOSED})


def random_hours(rng):
    start, end = sorted(rng.sample(range(6, 22), 2))
    return {DAYS: rng.sample(WEEK, rng.randint(1, 7)),
            START: f"{start:02}:00", END: f"{end:02}:00"}


def can_place(choices):
    """Whether each choice can have another day, by trying every way."""
    if not choices:
        return True
    first, *others = sorted(choices, key=len)
    return any(can_place([[day for day in other if day != taken]
                          for other in others]) for taken in first)


def random_case(rng):
    units = [van(f"van-{i}", rng.choice((250, 300, 500, 1000)),
                 base=rng.uniform(0, 5), works=random_hours(rng))
             for i in range(rng.randint(0, 5))]
    sites = [site(f"site-{i}", rng.choice((50, 150, 250, 250, 400)),
                  where=rng.uniform(0, 5), **{AVAILABILITY: rng.choice(
                      (None, None, random_hours(rng)))})
             for i in range(rng.randint(0, 9))]
    return units, sites


def test_what_is_always_true():
    """On 2,000 random sets of units and sites, the same ones every run."""
    rng = random.Random(7)
    reasons = Counter()
    for _ in range(2000):
        units, sites = random_case(rng)
        days = days_of(units, rng.randint(1, 14))
        given = copy.deepcopy((units, sites, days))
        assignments, unassigned = assign_sites(units, sites, days)
        choices = {(unit[ID], one[SITE_ID]): open_days(
            days[unit[ID]], unit[OPERATING_WINDOW], one[AVAILABILITY])
            for unit in units for one in sites}
        doses = {one[SITE_ID]: one[DOSES] for one in sites}
        placed = [site_id for ids in assignments.values() for site_id in ids]
        assert sorted(placed + list(unassigned)) == sorted(doses)
        left = {unit[ID]: unit[DOSE_CAPACITY] - sum(
            doses[site_id] for site_id in assignments[unit[ID]])
            for unit in units}
        assert all(amount >= 0 for amount in left.values())
        for unit_id, ids in assignments.items():
            assert can_place([choices[unit_id, site_id] for site_id in ids])
        for one in sites:
            site_id, needed = one[SITE_ID], one[DOSES]
            open_then = [unit[ID] for unit in units
                         if choices[unit[ID], site_id]]
            if site_id not in unassigned:
                continue
            enough = [unit_id for unit_id in open_then
                      if left[unit_id] >= needed]
            for unit_id in enough:  # none of them has a day for it
                assert not can_place([choices[unit_id, other] for other in (
                    *assignments[unit_id], site_id)])
            reasons[unassigned[site_id]] += 1
            assert unassigned[site_id] == (
                NO_UNITS if not units else CLOSED if not open_then
                else NO_DAYS if enough else TOO_FEW_DOSES)
        assert (units, sites, days) == given, "what it was given has changed"
    assert len(reasons) == 4  # every reason there is
