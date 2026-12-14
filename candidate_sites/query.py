"""
Queries for the candidate_sites collection.
"""
import data.db_connect as dbc

CANDIDATES_COLLECTION = 'candidate_sites'
ID = 'id'
NAME = 'name'
ADDRESS = 'address'
SITE_TYPE = 'site_type'
STATE_FIPS = 'state_fips'
COUNTY_FIPS = 'county_fips'
CAPACITY = 'capacity'


def get_access_candidates(county_fips, db=dbc.SE_DB):
    """
    Return the county's candidate sites as docs/access_contract.md
    candidates, {id, capacity, location}.
    """
    sites = dbc.read(CANDIDATES_COLLECTION, db=db, no_id=False,
                     filt={COUNTY_FIPS: county_fips})
    return [{ID: site[dbc.MONGO_ID],
             CAPACITY: site[CAPACITY],
             dbc.LOCATION: site[dbc.LOCATION]}
            for site in sites]
