from collections import defaultdict

from bson import ObjectId

import candidate_sites.query as candidates_qry
import data.db_connect as dbc
from geo.points import make_point
from routing.route_planner import order_sites

SITE_A = "site-a"
SITE_B = "site-b"
SITE_C = "site-c"


def east(degrees):
    """A point this far east of Binghamton, or west if it's negative."""
    return make_point(42, degrees - 76)


def test_order_sites_nearest_first():
    sites = {
        SITE_A: east(1),
        SITE_B: east(5),
        SITE_C: east(2)
    }
    assert order_sites(east(0), sites) == [SITE_A, SITE_C, SITE_B]


def test_order_sites_empty():
    assert order_sites(east(0), {}) == []


def test_tie_goes_to_first_listed_site():
    sites = {
        SITE_A: east(1),
        SITE_B: east(-1)
    }
    assert order_sites(east(0), sites) == [SITE_A, SITE_B]


def test_single_site():
    assert order_sites(east(0), {SITE_A: east(9)}) == [SITE_A]


def test_sites_at_identical_coordinates():
    sites = {
        SITE_A: east(1),
        SITE_B: east(1)
    }
    assert order_sites(east(0), sites) == [SITE_A, SITE_B]


def test_each_stop_is_the_nearest_left_in_mongodb(loaded_candidates):
    """A dozen or two real sites in every county, starting from another."""
    by_county = defaultdict(list)
    for site in candidates_qry.get_sites(db=dbc.TEST_DB):
        by_county[site[candidates_qry.COUNTY_FIPS]].append(site)
    for county_sites in by_county.values():
        base, *others = county_sites[::max(1, len(county_sites) // 12)]
        points = {site[candidates_qry.ID]: site[dbc.LOCATION]
                  for site in others}
        route = order_sites(base[dbc.LOCATION], points)
        assert sorted(route) == sorted(points)
        current, left = base[dbc.LOCATION], list(points)
        for stop in route:
            nearest = dbc.read_nearest(
                candidates_qry.CANDIDATES_COLLECTION, current, db=dbc.TEST_DB,
                filt={dbc.MONGO_ID: {'$in': [ObjectId(i) for i in left]}})
            # two sites can share a building, and either can come first
            assert points[stop] == nearest[dbc.LOCATION]
            current = points[stop]
            left.remove(stop)
