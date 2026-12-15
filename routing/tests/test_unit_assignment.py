import copy
import random

import pytest

from access.optimizer import DOSES, SITE_ID
from data.db_connect import LOCATION
from geo.points import make_point
from mobile_units.query import (ACTIVE, BASE_LOCATION, DOSE_CAPACITY, ID,
                                NAME)
from routing.unit_assignment import assign_sites, choose_units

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
VAN_3_CAPACITY = 500

SITE_A_DOSES = 80
SITE_B_DOSES = 40
SITE_C_DOSES = 10

TOO_MANY_DOSES = 101


def east(degrees):
    """A point this far east of Binghamton."""
    return make_point(42, degrees - 76)


def van(unit_id, capacity, active=True, base=0):
    """They all have the same name, since only the id tells units apart."""
    return {ID: unit_id, NAME: "Van", DOSE_CAPACITY: capacity,
            ACTIVE: active, BASE_LOCATION: east(base)}


def site(site_id, doses, where=0):
    return {SITE_ID: site_id, "name": "Town Hall", DOSES: doses,
            LOCATION: east(where)}


def assign(units, sites):
    """Split sites among every active unit."""
    return assign_sites(choose_units(units, len(units), sites), sites)


@pytest.fixture
def sample_units():
    # creates new list of vans for each test where necessary
    return [
        van(VAN_1, VAN_1_CAPACITY),
        van(VAN_2, VAN_2_CAPACITY),
        van(VAN_3, VAN_3_CAPACITY, active=False),
    ]


def test_assign_at_capacity(sample_units):
    # every site fits in some van
    sites = [
        site(SITE_A, SITE_A_DOSES),
        site(SITE_B, SITE_B_DOSES),
        site(SITE_C, SITE_C_DOSES)
    ]

    assignments, unassigned = assign(sample_units, sites)

    assert assignments == {
        VAN_1: [SITE_A, SITE_C],
        VAN_2: [SITE_B]
    }
    assert unassigned == []


def test_inactive_units(sample_units):
    # Van is big enough, but not active
    assignments, unassigned = assign(sample_units, [site(SITE_A, 200)])

    assert unassigned == [SITE_A]
    assert VAN_3 not in assignments


def test_site_too_big(sample_units):
    # 101 doses is more than the biggest active van (100)
    assignments, unassigned = assign(
        sample_units, [site(SITE_A, TOO_MANY_DOSES)]
    )

    assert assignments == {
        VAN_1: [],
        VAN_2: []
    }
    assert unassigned == [SITE_A]


def test_exact_fit_is_allowed(sample_units):
    # a site needing exactly the van's capacity still fits
    assignments, unassigned = assign(
        sample_units, [site(SITE_A, VAN_1_CAPACITY)]
    )

    assert assignments == {
        VAN_1: [SITE_A],
        VAN_2: []
    }
    assert unassigned == []


def test_zero_dose_site(sample_units):
    # a site that needs 0 doses should still be assigned
    assignments, unassigned = assign(sample_units, [site(SITE_A, 0)])

    assert assignments == {
        VAN_1: [SITE_A],
        VAN_2: []
    }
    assert unassigned == []


@pytest.mark.parametrize("doses", [SITE_A_DOSES, 0])
def test_no_units_at_all(doses):
    # an empty van list means every site is unassigned
    assignments, unassigned = assign([], [site(SITE_A, doses)])

    assert assignments == {}
    assert unassigned == [SITE_A]


def test_negative_doses(sample_units):
    # they would give a van more than it can carry
    sites = [site(SITE_A, VAN_1_CAPACITY), site(SITE_B, -1)]
    with pytest.raises(ValueError):
        assign(sample_units, sites)


def test_no_active_units():
    units = [van(VAN_1, VAN_1_CAPACITY, active=False)]

    assignments, unassigned = assign(units, [site(SITE_A, SITE_A_DOSES)])

    assert assignments == {}
    assert unassigned == [SITE_A]


def test_no_sites(sample_units):
    # nothing to assign, so each active van gets an empty list
    assignments, unassigned = assign(sample_units, [])

    assert assignments == {
        VAN_1: [],
        VAN_2: []
    }
    assert unassigned == []


def test_tied_vans_first_van_wins():
    # two vans with equal room: the first one listed gets the first site
    units = [van(VAN_1, VAN_1_CAPACITY), van(VAN_2, VAN_1_CAPACITY)]
    sites = [site(SITE_A, SITE_C_DOSES), site(SITE_B, SITE_C_DOSES)]

    assignments, unassigned = assign(units, sites)

    assert assignments == {
        VAN_1: [SITE_A],
        VAN_2: [SITE_B]
    }
    assert unassigned == []


def test_assignment_when_larger_site_comes_last():
    units = [van(VAN_1, VAN_1_CAPACITY), van(VAN_2, 90)]
    sites = [site(SITE_A, 90), site(SITE_B, VAN_1_CAPACITY)]

    assignments, unassigned = assign(units, sites)

    assert assignments == {
        VAN_1: [SITE_B],
        VAN_2: [SITE_A]
    }
    assert unassigned == []


def test_the_van_with_the_most_left_goes_however_far():
    units = [van(VAN_1, 100, base=0), van(VAN_2, 200, base=5)]
    assignments, _ = assign(units, [site(SITE_A, 50, where=0)])
    assert assignments == {VAN_1: [], VAN_2: [SITE_A]}


def test_equal_vans_and_sites_go_by_distance():
    """
    Counting from where each van was last sent: after A, van 1 is nearer to
    C than van 2 is, although van 2's base is nearer to it than van 1's.
    """
    units = [van(VAN_1, 100, base=0), van(VAN_2, 100, base=10)]
    sites = [site(SITE_D, 50, where=16), site(SITE_C, 50, where=6),
             site(SITE_B, 50, where=10.5), site(SITE_A, 50, where=5)]
    assignments, unassigned = assign(units, sites)
    assert assignments == {VAN_1: [SITE_A, SITE_C], VAN_2: [SITE_B, SITE_D]}
    assert unassigned == []


def random_case(rng):
    units = [van(f"van-{i}", rng.choice((250, 300, 500, 1000)),
                 active=rng.random() < .8, base=rng.uniform(0, 5))
             for i in range(rng.randint(0, 5))]
    sites = [site(f"site-{i}", rng.choice((50, 150, 250, 250, 400)),
                  where=rng.uniform(0, 5)) for i in range(rng.randint(0, 9))]
    return units, rng.randint(0, 6), sites


def test_what_is_always_true():
    """On 2,000 random sets of units and sites, the same ones every run."""
    rng = random.Random(7)
    for _ in range(2000):
        units, count, sites = random_case(rng)
        given = copy.deepcopy((units, sites))
        chosen = choose_units(units, count, sites)
        active = [unit for unit in units if unit[ACTIVE]]
        assert len(chosen) == min(count, len(active))
        assert all(unit in active for unit in chosen)
        rng.shuffle(units)
        assert choose_units(units, count, sites) == chosen

        assignments, unassigned = assign_sites(chosen, sites)
        doses = {one[SITE_ID]: one[DOSES] for one in sites}
        placed = [site_id for ids in assignments.values() for site_id in ids]
        assert sorted(placed + unassigned) == sorted(doses)
        left = {unit[ID]: unit[DOSE_CAPACITY] - sum(
            doses[site_id] for site_id in assignments[unit[ID]])
            for unit in chosen}
        assert all(amount >= 0 for amount in left.values())
        assert all(doses[site_id] > max(left.values(), default=-1)
                   for site_id in unassigned)
        assert sites == given[1], "what it was given has changed"
        assert sorted(units, key=lambda unit: unit[ID]) == given[0]


def test_the_vans_that_carry_the_most_are_chosen():
    """However far away they're based."""
    units = [van(VAN_1, 100, base=0), van(VAN_2, 300, base=9),
             van(VAN_3, 200, base=8)]
    chosen = choose_units(units, 2, [site(SITE_A, 50, where=0)])
    assert [unit[ID] for unit in chosen] == [VAN_2, VAN_3]


def test_of_equal_vans_the_nearest_to_any_site_are_chosen():
    """Not only to the first one. Equally near ones go by id."""
    units = [van(VAN_3, 100, base=7), van(VAN_1, 100, base=2),
             van(VAN_2, 100, base=7)]
    sites = [site(SITE_A, 50, where=0), site(SITE_B, 50, where=8)]
    chosen = choose_units(units, 2, sites)
    assert [unit[ID] for unit in chosen] == [VAN_2, VAN_3]
