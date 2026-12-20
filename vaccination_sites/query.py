"""
Queries for the vaccination_sites collection.

A site that someone added has them as its owner, and only counts for them.
The loaded ones have no owner, and count for everyone.

Adding, updating or deleting a site clears the access cache, whose saved
results depend on the sites.
"""
import access.cache as cache
import areas.query as areas_qry
import counties.query as counties_qry
import data.db_connect as dbc
from data.checks import check_fields
from geo.distance import distance_km, within_km
from geo.points import validate_point
from security.owners import add, seen_by
from security.security import OWNER

SITES_COLLECTION = 'vaccination_sites'
ID = 'id'
NAME = 'name'
ADDRESS = 'address'
STATE_FIPS = 'state_fips'
COUNTY_FIPS = 'county_fips'
CAPACITY = 'capacity'
ACTIVE = 'active'
FIELDS = (NAME, ADDRESS, STATE_FIPS, COUNTY_FIPS, dbc.LOCATION, CAPACITY,
          ACTIVE)
TEXT_FIELDS = (NAME, ADDRESS, STATE_FIPS, COUNTY_FIPS)
MAX_OWN_SITES = 100  # for each account, and as many candidate sites

# Why a site is rejected
BLANK = "can't be blank"
NOT_A_COUNT = 'must be a whole number of at least 0'
NOT_TRUE_OR_FALSE = 'must be true or false'
NOT_IN_STATE = 'is not a county in state'
TOO_FAR = (f'is over {counties_qry.MAX_KM_FROM_COUNTY} km from the center '
           'of its county and from each of its areas')


def get_sites(county_fips=None, owner=None, db=dbc.SE_DB):
    """
    Return the loaded sites and the owner's, all of them or only those in one
    county.
    """
    filt = seen_by(owner)
    if county_fips:
        filt[COUNTY_FIPS] = county_fips
    sites = dbc.read(SITES_COLLECTION, db=db, no_id=False, filt=filt)
    # the frontend needs an id for each site, so rename mongo's _id
    for site in sites:
        site[ID] = site.pop(dbc.MONGO_ID)
    return sites


def get_site(site_id, db=dbc.SE_DB):
    """Return the site with this id, or None if there's none."""
    site = dbc.read_one(SITES_COLLECTION, dbc.id_filter(site_id), db=db)
    if site:
        site[ID] = site.pop(dbc.MONGO_ID)
    return site


def add_site(site, owner=None, db=dbc.SE_DB):
    """
    Add a site, with every one of FIELDS, for its owner, and return its id.
    Raises ValueError, with the reason, if the site is invalid or they have
    MAX_OWN_SITES already.
    """
    _check(site, db)
    site_id = add(SITES_COLLECTION, site, owner, MAX_OWN_SITES, db=db)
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
        if dbc.update(SITES_COLLECTION, as_read, changes,
                      db=db).matched_count:
            cache.clear()
            return True
    return False


def delete_site(site_id, db=dbc.SE_DB):
    """Delete a site. Returns False if there's no such site."""
    if not dbc.delete(SITES_COLLECTION, dbc.id_filter(site_id), db=db):
        return False
    cache.clear()
    return True


def check_site(site, fields, optional=(), db=dbc.SE_DB):
    """
    Raise ValueError, with the reason, unless site has every one of fields
    and no others but optional ones, text in TEXT_FIELDS, a name, a valid
    location, a capacity that's a whole number of at least 0, and a county
    in its state.
    Returns that county. Candidate sites share these checks.
    """
    check_fields(site, fields, TEXT_FIELDS, optional)
    if not site[NAME].strip():
        raise ValueError(f'{NAME} {BLANK}')
    validate_point(site[dbc.LOCATION])
    capacity = site[CAPACITY]
    if (isinstance(capacity, bool) or not isinstance(capacity, int)
            or capacity < 0):
        raise ValueError(f'{CAPACITY} {NOT_A_COUNT}: {capacity!r}')
    county = dbc.read_one(counties_qry.COUNTIES_COLLECTION,
                          {dbc.MONGO_ID: site[COUNTY_FIPS]}, db=db)
    if not county or county[counties_qry.STATE_FIPS] != site[STATE_FIPS]:
        raise ValueError(f'{COUNTY_FIPS} {site[COUNTY_FIPS]!r} '
                         f'{NOT_IN_STATE} {site[STATE_FIPS]!r}')
    return county


def near_county(location, county, area_points):
    """
    Whether location is within MAX_KM_FROM_COUNTY of the county's center or
    of one of area_points, its areas. Very wide counties, such as Clark in
    Nevada, have pharmacies farther than that from the center, and the
    database has only the areas of the states that are on.
    """
    return (distance_km(location, county[dbc.LOCATION])
            <= counties_qry.MAX_KM_FROM_COUNTY
            or within_km(location, area_points,
                         counties_qry.MAX_KM_FROM_COUNTY))


def _check(site, db):
    county = check_site(site, FIELDS, db=db)
    if not isinstance(site[ACTIVE], bool):
        raise ValueError(f'{ACTIVE} {NOT_TRUE_OR_FALSE}: {site[ACTIVE]!r}')
    areas = areas_qry.get_areas(site[COUNTY_FIPS], db=db)
    if not near_county(site[dbc.LOCATION], county,
                       [area[dbc.LOCATION] for area in areas]):
        raise ValueError(f'{dbc.LOCATION} {TOO_FAR}')


def get_access_providers(county_fips, radius_km, owner=None, db=dbc.SE_DB):
    """
    Return, as docs/access_contract.md providers {id, active, location},
    every loaded site and every one of the owner's within radius_km of one of
    the county's areas. One radius query around the county's center finds
    them, so a few farther sites come back too; the access code checks each
    area's radius itself.
    """
    areas = areas_qry.get_areas(county_fips, db=db)
    if not areas:
        return []
    county = dbc.read_one(counties_qry.COUNTIES_COLLECTION,
                          {dbc.MONGO_ID: county_fips}, db=db)
    center = county[dbc.LOCATION]
    reach = radius_km + max(distance_km(center, area[dbc.LOCATION])
                            for area in areas)
    return get_providers_within(center, reach, owner, db=db)


def get_providers_within(location, radius_km, owner=None, db=dbc.SE_DB):
    """
    Return, as docs/access_contract.md providers, every loaded site and every
    one of the owner's within radius_km of location, nearest first. Inactive
    sites are included; the access code skips them itself.
    """
    return [_provider(site) for site in dbc.read_within(
        SITES_COLLECTION, location, radius_km, db=db, no_id=False,
        filt=seen_by(owner))]


def get_nearest_provider(location, owner=None, db=dbc.SE_DB):
    """
    Return the nearest to location of the active loaded sites and the owner's,
    at any distance, as a docs/access_contract.md provider, or None if none
    is active.
    """
    site = dbc.read_nearest(SITES_COLLECTION, location, db=db, no_id=False,
                            filt={ACTIVE: True, **seen_by(owner)})
    return _provider(site) if site else None


def _provider(site):
    return {ID: site[dbc.MONGO_ID],
            ACTIVE: site[ACTIVE],
            dbc.LOCATION: site[dbc.LOCATION]}
