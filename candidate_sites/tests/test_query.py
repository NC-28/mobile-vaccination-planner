from collections import defaultdict
from operator import itemgetter

import candidate_sites.query as qry
import counties.load as counties_load
import data.db_connect as dbc


def test_candidates_follow_the_contract(loaded_candidates):
    """
    docs/access_contract.md: {id, capacity, location}, for every site in
    the county and no other.
    """
    expected = defaultdict(list)
    for site in dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB,
                         no_id=False):
        expected[site[qry.COUNTY_FIPS]].append(
            {qry.ID: site[dbc.MONGO_ID],
             qry.CAPACITY: site[qry.CAPACITY],
             dbc.LOCATION: site[dbc.LOCATION]})
    by_id = itemgetter(qry.ID)
    for county_fips, candidates in expected.items():
        found = qry.get_access_candidates(county_fips, db=dbc.TEST_DB)
        assert sorted(found, key=by_id) == sorted(candidates, key=by_id)


def test_a_county_without_sites_has_no_candidates(loaded_candidates):
    sites = dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)
    county_fips = min({c[dbc.MONGO_ID] for c in counties_load.read_counties()}
                      - {site[qry.COUNTY_FIPS] for site in sites})
    assert qry.get_access_candidates(county_fips, db=dbc.TEST_DB) == []
