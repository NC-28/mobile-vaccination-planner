
import pytest
from routing.unit_assignment import assign_sites

# Van names
VAN_1 = "Van 1"
VAN_2 = "Van 2"
VAN_3 = "Van 3"

# Site names
SITE_A = "Site A"
SITE_B = "Site B"
SITE_C = "Site C"

# Dose amounts
VAN_1_CAPACITY = 100
VAN_2_CAPACITY = 50
VAN_3_CAPACITY = 500

SITE_A_DOSES = 80
SITE_B_DOSES = 40
SITE_C_DOSES = 10

TOO_MANY_DOSES = 101


@pytest.fixture
def sample_units():
    # creates new list of vans for each test where necessary
    return [
        {"name": VAN_1, "dose_capacity": VAN_1_CAPACITY, "active": True},
        {"name": VAN_2, "dose_capacity": VAN_2_CAPACITY, "active": True},
        {"name": VAN_3, "dose_capacity": VAN_3_CAPACITY, "active": False},
    ]


def test_assign_at_capacity(sample_units):
    # every site fits in some van
    allocations = {
        SITE_A: SITE_A_DOSES,
        SITE_B: SITE_B_DOSES,
        SITE_C: SITE_C_DOSES
    }

    assignments, unassigned = assign_sites(sample_units, allocations)

    assert assignments == {
        VAN_1: [SITE_A, SITE_C],
        VAN_2: [SITE_B]
    }
    assert unassigned == []


def test_inactive_units(sample_units):
    # Van is big enough, but not active
    assignments, unassigned = assign_sites(
        sample_units, {SITE_A: 200}
    )

    assert unassigned == [SITE_A]
    assert VAN_3 not in assignments


def test_site_too_big(sample_units):
    # 101 doses is more than the biggest active van (100)
    assignments, unassigned = assign_sites(
        sample_units, {SITE_A: TOO_MANY_DOSES}
    )

    assert assignments == {
        VAN_1: [],
        VAN_2: []
    }
    assert unassigned == [SITE_A]


def test_exact_fit_is_allowed(sample_units):
    # a site needing exactly the van's capacity still fits
    assignments, unassigned = assign_sites(
        sample_units, {SITE_A: VAN_1_CAPACITY}
    )

    assert assignments == {
        VAN_1: [SITE_A],
        VAN_2: []
    }
    assert unassigned == []


def test_zero_dose_site(sample_units):
    # a site that needs 0 doses should still be assigned
    assignments, unassigned = assign_sites(
        sample_units, {SITE_A: 0}
    )

    assert assignments == {
        VAN_1: [SITE_A],
        VAN_2: []
    }
    assert unassigned == []


def test_no_units_at_all():
    # an empty van list means every site is unassigned
    assignments, unassigned = assign_sites(
        [], {SITE_A: SITE_A_DOSES}
    )

    assert assignments == {}
    assert unassigned == [SITE_A]


def test_no_active_units():
    units = [
        {"name": VAN_1, "dose_capacity": VAN_1_CAPACITY, "active": False}
    ]

    assignments, unassigned = assign_sites(
        units, {SITE_A: SITE_A_DOSES}
    )

    assert assignments == {}
    assert unassigned == [SITE_A]


def test_no_sites(sample_units):
    # nothing to assign, so each active van gets an empty list
    assignments, unassigned = assign_sites(sample_units, {})

    assert assignments == {
        VAN_1: [],
        VAN_2: []
    }
    assert unassigned == []


def test_tied_vans_first_van_wins():
    # two vans with equal room: the first one listed gets the first site
    units = [
        {"name": VAN_1, "dose_capacity": VAN_1_CAPACITY, "active": True},
        {"name": VAN_2, "dose_capacity": VAN_1_CAPACITY, "active": True},
    ]

    allocations = {
        SITE_A: SITE_C_DOSES,
        SITE_B: SITE_C_DOSES
    }

    assignments, unassigned = assign_sites(units, allocations)

    assert assignments == {
        VAN_1: [SITE_A],
        VAN_2: [SITE_B]
    }
    assert unassigned == []


# testing
@pytest.mark.xfail(strict=True, reason=(
    "assign_sites gives each site to the van with the most room left, in "
    "the order the sites are listed, so a larger site listed later can be "
    "left unassigned. Remove this marker when assign_sites is fixed."))
def test_assignment_when_larger_site_comes_last():
    units = [
        {"name": VAN_1, "dose_capacity": VAN_1_CAPACITY, "active": True},
        {"name": VAN_2, "dose_capacity": 90, "active": True},
    ]

    allocations = {
        SITE_A: 90,
        SITE_B: VAN_1_CAPACITY
    }

    assignments, unassigned = assign_sites(units, allocations)

    assert assignments == {
        VAN_1: [SITE_B],
        VAN_2: [SITE_A]
    }
    assert unassigned == []
