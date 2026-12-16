"""
Expected values come from the raw listing, the Census files and MongoDB,
so these tests check the loader against its sources rather than against
copied numbers.
"""
import csv
from collections import Counter

import pytest

import areas.load as areas_load
import areas.query as areas_qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import states.load as states_load
import vaccination_sites.load as load
import vaccination_sites.query as qry
from data.checks import check_fields
from geo.points import make_point, to_lat_lon
from security.security import OWNER


@pytest.fixture(scope='module')
def listing_rows():
    with open(load.MEDICAID_PHARMACIES, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope='module')
def read_result():
    return load.read_sites()


def test_sites_are_the_rows_not_skipped(listing_rows, read_result):
    """Every row is skipped or becomes a site with its own name and point."""
    sites, skipped = read_result

    def raw(row):
        return row['mmis_name'], row['latitude'], row['longitude']

    kept = (Counter(map(raw, listing_rows))
            - Counter(raw(row) for _, row in skipped))
    expected = Counter()
    for (name, lat, lon), n in kept.items():
        expected[name, float(lat), float(lon)] += n
    found = Counter()
    for site in sites:
        lat, lon = to_lat_lon(site[dbc.LOCATION])
        found[site['name'], lat, lon] += 1
    assert found == expected


def test_closed_chain_is_not_loaded(read_result):
    names = [site['name'].upper() for site in read_result[0]]
    assert not [name for name in names if load.CLOSED_CHAIN in name]


def test_every_site_has_fields_that_fit(read_result):
    for site in read_result[0]:
        check_fields(site, qry.FIELDS, qry.TEXT_FIELDS)


def test_listing_counties_match_census_counties(listing_rows):
    """A county name that matched nothing would drop its pharmacies."""
    state_fips = {s['code']: s['fips'] for s in states_load.read_states()}
    census = {(c['state_fips'], load.county_key(c['name']))
              for c in counties_load.read_counties()}
    listed = {(state_fips[r['state']], load.county_key(r['county']))
              for r in listing_rows if r['county'] != load.OUT_OF_STATE}
    assert listed <= census


def test_rows_skipped_for_location_are_far_from_their_county(
        indexed_counties, read_result):
    """MongoDB confirms each row skipped for its location is too far away."""
    state_fips = {s['code']: s['fips'] for s in states_load.read_states()}
    for reason, row in read_result[1]:
        if reason != load.BAD_LOCATION:
            continue
        try:
            point = make_point(row['latitude'], row['longitude'])
        except ValueError:
            continue  # unusable coordinates are reason enough
        nearby = dbc.read_within(counties_qry.COUNTIES_COLLECTION, point,
                                 load.MAX_KM_FROM_COUNTY, db=dbc.TEST_DB)
        own = (state_fips[row['state']], load.county_key(row['county']))
        assert own not in {(c['state_fips'], load.county_key(c['name']))
                           for c in nearby}


def test_out_of_state_sites_follow_the_border_rule(indexed_areas,
                                                   read_result):
    """MongoDB, not the loader's distance code, finds the nearby areas."""
    sites, skipped = read_result
    # Out of state means outside every state that has areas loaded.
    area_states = {a['state_fips'] for a in areas_load.read_areas()}

    def near_an_area(point):
        return dbc.read_within(areas_qry.AREAS_COLLECTION, point,
                               load.BORDER_KM, db=dbc.TEST_DB) != []

    out_of_state = [s[dbc.LOCATION] for s in sites
                    if s['state_fips'] not in area_states]
    too_far = [make_point(row['latitude'], row['longitude'])
               for reason, row in skipped if reason == load.NOT_NEAR_AREA]
    assert all(near_an_area(point) for point in out_of_state)
    assert not any(near_an_area(point) for point in too_far)


def test_loading_again_replaces_the_sites(loaded_sites, read_result):
    load.load_sites(db=dbc.TEST_DB)
    loaded = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB)
    assert len(loaded) == len(read_result[0])


def test_loading_again_keeps_peoples_own_sites(read_result):
    """With their ids, also the ones that are just like a loaded one."""
    load.load_sites(db=dbc.TEST_DB)
    ids = [dbc.create(
        qry.SITES_COLLECTION, {**read_result[0][0], OWNER: owner},
        db=dbc.TEST_DB).inserted_id for owner in ('nihaal', 'nihaa')]
    before = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    load.load_sites(db=dbc.TEST_DB)
    after = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    dbc.drop(qry.SITES_COLLECTION, db=dbc.TEST_DB)

    def own(sites):
        return [site for site in sites if site.get(OWNER)]
    assert own(after) == own(before)
    assert [site[dbc.MONGO_ID] for site in own(after)] == list(map(str, ids))
    assert len(after) == len(before)
    assert (len({site[dbc.MONGO_ID] for site in (*before, *after)})
            == 2 * len(read_result[0]) + len(ids))  # the others are new
