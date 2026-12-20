"""
Queries for the mobile_units collection: the vehicles and teams that run
clinics at the sites a campaign chooses. Each has an owner, the person who
added it.
"""
import areas.query as areas_qry
import counties.query as counties_qry
import data.db_connect as dbc
from access.validation import is_whole
from data.checks import check_fields, check_hours
from geo.distance import within_km
from geo.points import validate_point
from security.owners import add, owned_by
from security.security import OWNER

UNITS_COLLECTION = 'mobile_units'
ID = 'id'
NAME = 'name'
DOSE_CAPACITY = 'dose_capacity'  # the most doses it can give in a campaign
ACTIVE = 'active'
OPERATING_WINDOW = 'operating_window'  # its working hours
BASE_LOCATION = 'base_location'  # where its routes start
FIELDS = (NAME, DOSE_CAPACITY, ACTIVE, OPERATING_WINDOW, BASE_LOCATION)
TEXT_FIELDS = (NAME,)
MAX_UNITS = 20  # for each account

# Why a unit is rejected
BLANK = "can't be blank"
NOT_A_CAPACITY = 'must be a whole number of at least 1'
NOT_TRUE_OR_FALSE = 'must be true or false'
TOO_FAR = (f'is over {counties_qry.MAX_KM_FROM_COUNTY} km from the center '
           'of every county and from every area')


def get_units(owner=None, db=dbc.SE_DB):
    """Return every mobile unit of one person, or those nobody owns."""
    units = dbc.read(UNITS_COLLECTION, db=db, no_id=False,
                     filt=owned_by(owner))
    for unit in units:
        unit[ID] = unit.pop(dbc.MONGO_ID)
    return units


def get_unit(unit_id, db=dbc.SE_DB):
    """Return the unit with this id, or None if there's none."""
    unit = dbc.read_one(UNITS_COLLECTION, dbc.id_filter(unit_id), db=db)
    if unit:
        unit[ID] = unit.pop(dbc.MONGO_ID)
    return unit


def add_unit(unit, owner=None, db=dbc.SE_DB):
    """
    Add a unit, with every one of FIELDS, for its owner, and return its id.
    Raises ValueError, with the reason, if the unit is invalid or they have
    MAX_UNITS already.
    """
    _check(unit, db)
    return add(UNITS_COLLECTION, unit, owner, MAX_UNITS, db=db)


def update_unit(unit_id, changes, db=dbc.SE_DB):
    """
    Change some of a unit's fields. Returns False if there's no such unit.
    Raises ValueError, with the reason, if the changed unit is invalid.
    """
    unit = get_unit(unit_id, db=db)
    if not unit:
        return False
    del unit[ID]
    unit.pop(OWNER, None)  # so that changes can't name one either
    _check({**unit, **changes}, db)
    if changes:
        dbc.update(UNITS_COLLECTION, dbc.id_filter(unit_id), changes, db=db)
    return True


def delete_unit(unit_id, db=dbc.SE_DB):
    """Delete a unit. Returns False if there's no such unit."""
    return bool(dbc.delete(UNITS_COLLECTION, dbc.id_filter(unit_id), db=db))


def _check(unit, db):
    """Raise ValueError, with the reason, if a unit is invalid."""
    check_fields(unit, FIELDS, TEXT_FIELDS)
    if not unit[NAME].strip():
        raise ValueError(f'{NAME} {BLANK}')
    capacity = unit[DOSE_CAPACITY]
    if not is_whole(capacity) or capacity < 1:
        raise ValueError(f'{DOSE_CAPACITY} {NOT_A_CAPACITY}: {capacity!r}')
    if not isinstance(unit[ACTIVE], bool):
        raise ValueError(f'{ACTIVE} {NOT_TRUE_OR_FALSE}: {unit[ACTIVE]!r}')
    check_hours(OPERATING_WINDOW, unit[OPERATING_WINDOW])
    base = unit[BASE_LOCATION]
    validate_point(base)
    places = [county[dbc.LOCATION] for county in dbc.read(
        counties_qry.COUNTIES_COLLECTION, db=db)]
    area = dbc.read_nearest(areas_qry.AREAS_COLLECTION, base, db=db)
    if area:
        places.append(area[dbc.LOCATION])
    if not within_km(base, places, counties_qry.MAX_KM_FROM_COUNTY):
        raise ValueError(f'{BASE_LOCATION} {TOO_FAR}')
