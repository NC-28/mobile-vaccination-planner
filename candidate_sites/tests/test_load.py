"""
Expected values come from the raw files, the Census files and MongoDB, so
these tests check the loader against its sources rather than against
copied numbers.
"""
import glob
import json
import os
from collections import Counter, defaultdict

import pytest

import areas.load as areas_load
import areas.query as areas_qry
import candidate_sites.load as load
import candidate_sites.query as qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import vaccination_sites.query as sites_qry
from data.checks import check_fields
from geo.distance import distance_km
from geo.points import make_point
from security.security import OWNER

# Radii to search for a site's nearest tract, smallest first: the first one
# that finds any tract finds the nearest.
SEARCH_KM = (1, 10, 100)


@pytest.fixture(scope='module')
def read_result():
    return load.read_candidates()


def raw_features(pattern):
    """The features of the raw files matching pattern, read directly."""
    features = []
    for file_path in glob.glob(os.path.join(load.RAW_DATA, pattern)):
        with open(file_path, encoding=load.ENCODING) as raw_file:
            features += json.load(raw_file)[load.FEATURES]
    return features


@pytest.fixture(scope='module')
def raw_buildings():
    """
    (site type, name, lon, lat, county the source names) for every feature
    in the raw files. name and county are None where the source has none.
    """
    buildings = []

    def add(site_type, feature, name, county):
        lon, lat = feature[load.GEOMETRY][load.COORDINATES]
        buildings.append((site_type, name, lon, lat, county))

    for site_type, pattern in load.NYSED_FILES.items():
        for feature in raw_features(pattern):
            props = feature[load.PROPERTIES]
            add(site_type, feature, props[load.NYSED_NAME],
                props[load.NYSED_COUNTY])
    for feature in raw_features(load.USGS_TOWN_HALLS):
        add(qry.TOWN_HALL, feature,
            feature[load.PROPERTIES][load.USGS_NAME], None)
    for feature in raw_features(load.OSM_COMMUNITY_CENTRES):
        tags = feature[load.PROPERTIES][load.OSM_TAGS]
        add(qry.COMMUNITY_CENTER, feature, tags.get(load.OSM_NAME), None)
    return buildings


def site_key(site):
    return (site[qry.NAME], *site[dbc.LOCATION][load.COORDINATES])


@pytest.fixture(scope='module')
def area_points():
    """County FIPS -> the points of its areas, from the Census tract files."""
    points = defaultdict(list)
    for area in areas_load.read_areas():
        points[area[areas_qry.COUNTY_FIPS]].append(area[dbc.LOCATION])
    return points


def in_reach(point, points):
    return any(distance_km(point, p) <= load.MAX_KM_FROM_COUNTY
               for p in points)


@pytest.fixture(scope='module')
def source_counties(raw_buildings, area_points):
    """
    For each named building, keyed like site_key, the FIPS of the county its
    source names, or None if it names none or none of that county's areas
    is within reach of the building.
    """
    fips_by_name = {load.county_key(c[counties_qry.NAME]): c[dbc.MONGO_ID]
                    for c in counties_load.read_counties()
                    if c[dbc.MONGO_ID] in area_points}
    found = {}
    for _, name, lon, lat, county in raw_buildings:
        if not name:
            continue
        fips = None
        if county and county != load.NOT_A_COUNTY:
            fips = fips_by_name[load.county_key(county)]
            if not in_reach(make_point(lat, lon), area_points[fips]):
                fips = None
        found[name, lon, lat] = fips
    return found


def test_sites_are_the_named_buildings(raw_buildings, read_result):
    """Each named building is one site of its type; the rest are skipped."""
    sites, skipped = read_result
    named = Counter(b[:4] for b in raw_buildings if b[1])
    found = Counter((site[qry.SITE_TYPE],) + site_key(site) for site in sites)
    assert found == named
    unnamed = len(raw_buildings) - sum(named.values())
    assert [reason for reason, _ in skipped] == [load.NO_NAME] * unnamed


def test_every_site_gets_the_default_capacity(read_result):
    assert {site[qry.CAPACITY] for site in read_result[0]} == {
        qry.DEFAULT_CAPACITY}


def test_every_site_has_fields_that_fit(read_result):
    for site in read_result[0]:
        check_fields(site, qry.FIELDS, sites_qry.TEXT_FIELDS)


def test_a_source_county_within_reach_is_kept(source_counties, read_result):
    kept = [(site, source_counties[site_key(site)])
            for site in read_result[0] if source_counties[site_key(site)]]
    assert kept
    assert all(site[qry.COUNTY_FIPS] == fips for site, fips in kept)


def nearest_area(point):
    for km in SEARCH_KM:
        near = dbc.read_within(areas_qry.AREAS_COLLECTION, point, km,
                               db=dbc.TEST_DB)
        if near:
            return near[0]


def test_other_sites_get_the_nearest_tracts_county(
        indexed_areas, source_counties, read_result):
    """MongoDB, not the loader's distance code, finds the nearest tract."""
    others = [site for site in read_result[0]
              if not source_counties[site_key(site)]]
    assert others
    for site in others:
        nearest = nearest_area(site[dbc.LOCATION])
        assert site[qry.COUNTY_FIPS] == nearest[areas_qry.COUNTY_FIPS]


def test_each_site_is_in_its_countys_state(read_result):
    state_fips = {c[dbc.MONGO_ID]: c[counties_qry.STATE_FIPS]
                  for c in counties_load.read_counties()}
    assert all(site[qry.STATE_FIPS] == state_fips[site[qry.COUNTY_FIPS]]
               for site in read_result[0])


def test_loading_again_replaces_the_sites(loaded_candidates, read_result):
    load.load_candidates(db=dbc.TEST_DB)
    loaded = dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)
    assert len(loaded) == len(read_result[0])


def test_loading_again_keeps_peoples_own_sites(read_result):
    """With their ids, also the ones that are just like a loaded one."""
    load.load_candidates(db=dbc.TEST_DB)
    ids = [dbc.create(
        qry.CANDIDATES_COLLECTION, {**read_result[0][0], OWNER: owner},
        db=dbc.TEST_DB).inserted_id for owner in ('nihaal', 'nihaa')]
    before = dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    load.load_candidates(db=dbc.TEST_DB)
    after = dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    dbc.drop(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)

    def own(sites):
        return [site for site in sites if site.get(OWNER)]
    assert own(after) == own(before)
    assert [site[dbc.MONGO_ID] for site in own(after)] == list(map(str, ids))
    assert len(after) == len(before)
    assert (len({site[dbc.MONGO_ID] for site in (*before, *after)})
            == 2 * len(read_result[0]) + len(ids))  # the others are new
