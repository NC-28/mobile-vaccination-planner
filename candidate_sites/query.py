"""
Queries for the candidate_sites collection.

A site that someone added has them as its owner, and only counts for them.
The loaded ones have no owner, and count for everyone.

Adding, updating or deleting a site clears the access cache, whose saved
results depend on the candidate sites.
"""
import access.cache as cache
import areas.query as areas_qry
import counties.query as counties_qry
import data.db_connect as dbc
import vaccination_sites.query as sites_qry
from data.checks import check_hours
from geo.distance import distance_km
from security.owners import add, seen_by
from security.security import OWNER

CANDIDATES_COLLECTION = 'candidate_sites'
ID = 'id'
NAME = 'name'
ADDRESS = 'address'
SITE_TYPE = 'site_type'
STATE_FIPS = 'state_fips'
COUNTY_FIPS = 'county_fips'
CAPACITY = 'capacity'
AVAILABILITY = 'availability'
FIELDS = (NAME, ADDRESS, SITE_TYPE, STATE_FIPS, COUNTY_FIPS, dbc.LOCATION,
          CAPACITY)
OPTIONAL_FIELDS = (AVAILABILITY,)  # no source has it; planners add it

# FEMA's Community Vaccination Centers Playbook (April 23, 2021) gives a
# Type 5 (mobile) clinic about 250 vaccinations a day, whatever the building.
# A site hosts one mobile clinic day, so that is its capacity for a campaign.
DEFAULT_CAPACITY = 250

# Site types
LIBRARY = 'library'
COLLEGE = 'college'
SCHOOL = 'school'
TOWN_HALL = 'town_hall'
COMMUNITY_CENTER = 'community_center'
SITE_TYPES = (LIBRARY, COLLEGE, SCHOOL, TOWN_HALL, COMMUNITY_CENTER)

# Why a site is rejected
NOT_A_SITE_TYPE = f'must be one of {SITE_TYPES}'
TOO_FAR = (f'is over {counties_qry.MAX_KM_FROM_COUNTY} km from every area '
           'in its county')


def get_sites(county_fips=None, owner=None, db=dbc.SE_DB):
    """
    Return the loaded sites and the owner's, all of them or only those in one
    county.
    """
    filt = seen_by(owner)
    if county_fips:
        filt[COUNTY_FIPS] = county_fips
    sites = dbc.read(CANDIDATES_COLLECTION, db=db, no_id=False, filt=filt)
    for site in sites:
        site[ID] = site.pop(dbc.MONGO_ID)
    return sites


def get_site(site_id, db=dbc.SE_DB):
    """Return the site with this id, or None if there's none."""
    site = dbc.read_one(CANDIDATES_COLLECTION, dbc.id_filter(site_id), db=db)
    if site:
        site[ID] = site.pop(dbc.MONGO_ID)
    return site


def get_hours(site_ids, db=dbc.SE_DB):
    """
    Return the opening hours of the sites with these ids, by id. One that
    has none, or that doesn't exist, isn't in it.
    """
    ids = [dbc.id_filter(site_id)[dbc.MONGO_ID] for site_id in site_ids]
    sites = dbc.read(CANDIDATES_COLLECTION, db=db, no_id=False,
                     filt={dbc.MONGO_ID: {'$in': ids}})
    return {site[dbc.MONGO_ID]: site[AVAILABILITY] for site in sites
            if site.get(AVAILABILITY)}


def add_site(site, owner=None, db=dbc.SE_DB):
    """
    Add a site, with every one of FIELDS and optionally AVAILABILITY, for its
    owner, and return its id. Raises ValueError, with the reason, if it's
    invalid or they have as many as an account can have.
    """
    _check(site, db)
    site_id = add(CANDIDATES_COLLECTION, site, owner, sites_qry.MAX_OWN_SITES,
                  db=db)
    cache.clear()
    return site_id


def update_site(site_id, changes, db=dbc.SE_DB):
    """
    Change some of a site's fields. Returns False if there's no such site.
    Raises ValueError, with the reason, if the changed site is invalid.
    It's saved only if the site is still as it was read. If someone changed
    it meanwhile, that's checked again, since two valid changes can make an
    invalid site.
    """
    while site := get_site(site_id, db=db):
        del site[ID]
        as_read = {**site, **dbc.id_filter(site_id)}
        site.pop(OWNER, None)  # so that changes can't name one either
        _check({**site, **changes}, db)
        if not changes:
            return True
        if dbc.update(CANDIDATES_COLLECTION, as_read, changes,
                      db=db).matched_count:
            cache.clear()
            return True
    return False


def delete_site(site_id, db=dbc.SE_DB):
    """Delete a site. Returns False if there's no such site."""
    if not dbc.delete(CANDIDATES_COLLECTION, dbc.id_filter(site_id), db=db):
        return False
    cache.clear()
    return True


def _check(site, db):
    """
    The vaccination site checks, then a known site type, valid hours if it
    has any (None clears them), and an area of the county within reach:
    long counties like Suffolk have real sites farther than that from the
    county's center.
    """
    sites_qry.check_site(site, FIELDS, OPTIONAL_FIELDS, db=db)
    if site[SITE_TYPE] not in SITE_TYPES:
        raise ValueError(f'{SITE_TYPE} {NOT_A_SITE_TYPE}: '
                         f'{site[SITE_TYPE]!r}')
    if site.get(AVAILABILITY) is not None:
        check_hours(AVAILABILITY, site[AVAILABILITY])
    if not any(distance_km(site[dbc.LOCATION], area[dbc.LOCATION])
               <= counties_qry.MAX_KM_FROM_COUNTY
               for area in areas_qry.get_areas(site[COUNTY_FIPS], db=db)):
        raise ValueError(f'{dbc.LOCATION} {TOO_FAR}')


def get_access_candidates(county_fips, owner=None, db=dbc.SE_DB):
    """
    Return the county's loaded candidate sites and the owner's, as
    docs/access_contract.md candidates, {id, capacity, location}, each with
    the name and address that saved results keep.
    """
    return [{field: site[field]
             for field in (ID, NAME, ADDRESS, CAPACITY, dbc.LOCATION)}
            for site in get_sites(county_fips, owner, db=db)]
