"""
Queries for the counties collection.
"""
import data.db_connect as dbc

COUNTIES_COLLECTION = 'counties'
FIPS = 'fips'
NAME = 'name'
STATE_FIPS = 'state_fips'
POPULATION = 'population'

# A site farther than this from its county is in the wrong place, such as
# lat/lon swapped or a 0, 0 placeholder.
MAX_KM_FROM_COUNTY = 100


def get_counties(state_fips, db=dbc.SE_DB):
    """Return every county in the state with this FIPS code."""
    return dbc.read(COUNTIES_COLLECTION, db=db, filt={STATE_FIPS: state_fips})
