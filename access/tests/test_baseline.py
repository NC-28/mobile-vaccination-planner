import math
import random
from unittest.mock import patch

import pytest

from access.baseline import area_has_access, providers_in_range
from access.geo import distance_km
from areas.load import TEST_STATES, read_areas
from geo.distance import MAX_DISTANCE_KM
from geo.points import make_point
from vaccination_sites.load import read_sites


def test_active_provider_in_range(areas, providers):
    assert providers_in_range(areas[0]["location"], providers, 5) == ["p1"]


def test_inactive_provider_is_ignored(areas, providers):
    a7 = areas[6]   # sits exactly on inactive provider p2
    assert providers_in_range(a7["location"], providers, 5) == []


def test_area_has_access(areas, providers):
    assert area_has_access(areas[2], providers, 5)       # a3, 3.3 km
    assert not area_has_access(areas[2], providers, 3)   # radius too small
    assert not area_has_access(areas[3], providers, 5)   # a4, 10 km


def test_search_stops_at_the_first_provider_in_range(areas, providers):
    with patch("access.baseline.distance_km", wraps=distance_km) as spy:
        assert area_has_access(areas[0], providers, 5)   # p1 is the first
    assert spy.call_count == 1


@pytest.fixture(scope="module")
def real_places():
    """The first area of each county, and how far every site is from it."""
    by_county = {}
    for area in read_areas():
        by_county.setdefault(area["county_fips"], area)
    sites = read_sites(codes=TEST_STATES)[0]
    return [(area, sites, [distance_km(area["location"], site["location"])
                           for site in sites]) for area in by_county.values()]


@pytest.mark.parametrize("radius", [0.1, 1, 5, 50, MAX_DISTANCE_KM])
def test_skipping_far_sites_changes_nothing(real_places, radius):
    """The answer is the same as from measuring every distance."""
    for area, sites, distances in real_places:
        assert (area_has_access(area, sites, radius)
                == any(km <= radius for km in distances))


def test_a_site_exactly_at_the_radius(real_places):
    for area, sites, distances in real_places:
        nearest = min(distances)
        assert area_has_access(area, sites, nearest)
        assert not area_has_access(area, sites, math.nextafter(nearest, 0))


def test_a_site_due_north_exactly_at_the_radius():
    """Then the latitude alone is the whole distance."""
    rng = random.Random(7)
    for _ in range(1000):
        lat, lon = rng.uniform(-80, 80), rng.uniform(-180, 180)
        area = {"location": make_point(lat, lon)}
        site = {"location": make_point(lat + rng.uniform(0.001, 5), lon)}
        for here, there in ((area, site), (site, area)):
            radius = distance_km(here["location"], there["location"])
            assert area_has_access(here, [there], radius)
