"""
Tests for storing mobile units, on the real MongoDB. What is stored is read
directly from the database, not through the functions being tested.
"""
import math
from collections import defaultdict

import pytest
from bson import ObjectId

import areas.load as areas_load
import areas.query as areas_qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import mobile_units.query as qry
from data.checks import DAYS, END, MAX_TEXT, START
from geo.distance import distance_km, within_km
from geo.points import make_point, to_lat_lon
from security.security import OWNER

ME, SOMEONE_ELSE = 'planner', 'plan'
NOT_AN_ID = 'not an id'
BINGHAMTON, ALBANY = make_point(42.0965, -75.9121), make_point(42.65, -73.75)
RIDGECREST = make_point(35.6225, -117.6709)
AT_SEA = make_point(30.0, -125.0)  # off Baja California
NEW = {
    qry.NAME: 'Van 1',
    qry.DOSE_CAPACITY: 500,
    qry.ACTIVE: True,
    qry.OPERATING_WINDOW: {DAYS: ['Mon', 'Tue'], START: '09:00', END: '17:00'},
    qry.BASE_LOCATION: BINGHAMTON,
}
# A valid change to every field
CHANGES = {
    qry.NAME: 'x' * MAX_TEXT,
    qry.DOSE_CAPACITY: 1,
    qry.ACTIVE: False,
    qry.OPERATING_WINDOW: {DAYS: ['Sat'], START: '10:00', END: '15:30'},
    qry.BASE_LOCATION: ALBANY,
}


def swapped(point):
    """The point with its latitude and longitude the wrong way round."""
    lat, lon = to_lat_lon(point)
    return make_point(lon, lat)


# Changes that each make a unit invalid
BAD_CHANGES = [
    *({qry.NAME: value} for value in (
        '', ' ', 5, None, 'x' * (MAX_TEXT + 1))),
    *({qry.DOSE_CAPACITY: value} for value in (
        0, -1, 1.5, True, '500', None, math.nan, math.inf, 2 ** 63)),
    *({qry.ACTIVE: value} for value in ('no', 0, None)),
    *({qry.OPERATING_WINDOW: value} for value in ('9 AM - 5 PM', None)),
    *({qry.BASE_LOCATION: value} for value in (
        None, '38 Hawley Street', swapped(BINGHAMTON), make_point(0, 0))),
    {qry.ID: NOT_AN_ID},
    {OWNER: SOMEONE_ELSE},
    {OWNER: None},
    {'county_fips': '36007'},
]

pytestmark = pytest.mark.usefixtures('no_units')


def in_database():
    """Every stored unit by id, in the form the queries return."""
    units = {}
    for doc in dbc.read(qry.UNITS_COLLECTION, db=dbc.TEST_DB, no_id=False):
        unit_id = doc.pop(dbc.MONGO_ID)
        units[unit_id] = {**doc, qry.ID: unit_id}
    return units


def store(**changes):
    """Store a unit directly, and return it as it would be read."""
    doc = {**NEW, **changes}
    unit_id = dbc.create(qry.UNITS_COLLECTION, dict(doc),
                         db=dbc.TEST_DB).inserted_id
    return {**doc, qry.ID: str(unit_id)}


@pytest.mark.parametrize('unit', [NEW, CHANGES], ids=['new', 'changed'])
def test_add_a_unit(unit):
    unit_id = qry.add_unit(unit, db=dbc.TEST_DB)
    added = {**unit, qry.ID: unit_id}
    assert in_database() == {unit_id: added}
    assert qry.get_unit(unit_id, db=dbc.TEST_DB) == added


def test_get_units():
    assert qry.get_units(db=dbc.TEST_DB) == []
    stored = [store(), store(**CHANGES)]
    assert qry.get_units(db=dbc.TEST_DB) == stored


def test_the_units_of_each_person():
    """Each has its owner, and the ones from before have none."""
    before = store()
    mine, theirs = (qry.add_unit(NEW, owner, db=dbc.TEST_DB)
                    for owner in (ME, SOMEONE_ELSE))
    for owner, unit in ((ME, {**NEW, OWNER: ME, qry.ID: mine}),
                        (SOMEONE_ELSE, {**NEW, OWNER: SOMEONE_ELSE,
                                        qry.ID: theirs}), (None, before)):
        assert in_database()[unit[qry.ID]] == unit
        assert qry.get_units(owner, db=dbc.TEST_DB) == [unit]


def test_an_edit_keeps_the_owner():
    """And can't change it, not even to the same one."""
    unit = store(**{OWNER: ME})
    assert qry.update_unit(unit[qry.ID], CHANGES, db=dbc.TEST_DB)
    updated = {unit[qry.ID]: {**unit, **CHANGES}}
    assert in_database() == updated
    for owner in (ME, SOMEONE_ELSE, None):
        with pytest.raises(ValueError):
            qry.update_unit(unit[qry.ID], {OWNER: owner}, db=dbc.TEST_DB)
    assert in_database() == updated


def test_how_many_units_an_account_can_have():
    for _ in range(qry.MAX_UNITS):
        qry.add_unit(NEW, ME, db=dbc.TEST_DB)
    stored = in_database()
    with pytest.raises(ValueError, match=str(qry.MAX_UNITS)):
        qry.add_unit(NEW, ME, db=dbc.TEST_DB)
    assert in_database() == stored
    assert qry.add_unit(NEW, SOMEONE_ELSE, db=dbc.TEST_DB)


def test_the_base_can_be_anywhere_in_new_york():
    """
    In every county, even where its residents live farthest from its center.
    With latitude and longitude swapped, it's nowhere near one.
    """
    centers = {county[dbc.MONGO_ID]: county[dbc.LOCATION]
               for county in counties_load.read_counties()}
    areas = defaultdict(list)
    for area in areas_load.read_areas():
        areas[area[areas_qry.COUNTY_FIPS]].append(area[dbc.LOCATION])
    bases = [max(places, key=lambda place: distance_km(place, centers[fips]))
             for fips, places in areas.items()]
    for base in bases:
        qry.add_unit({**NEW, qry.BASE_LOCATION: base}, db=dbc.TEST_DB)
        with pytest.raises(ValueError):
            qry.add_unit({**NEW, qry.BASE_LOCATION: swapped(base)},
                         db=dbc.TEST_DB)
    stored = [unit[qry.BASE_LOCATION] for unit in in_database().values()]
    assert stored == bases


@pytest.fixture
def california_areas():
    """California's areas, with the index on their location, dropped after."""
    dbc.load_docs(areas_qry.AREAS_COLLECTION, areas_load.read_areas(
        [areas_load.tract_file('CA')]), db=dbc.TEST_DB)
    yield
    dbc.drop(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)


def test_a_base_far_from_every_center_but_near_an_area(california_areas):
    """In the east of Kern County, California, far from its center."""
    centers = [county[dbc.LOCATION]
               for county in counties_load.read_counties()]
    assert not within_km(RIDGECREST, centers,
                         counties_qry.MAX_KM_FROM_COUNTY)
    qry.add_unit({**NEW, qry.BASE_LOCATION: RIDGECREST}, db=dbc.TEST_DB)
    assert [unit[qry.BASE_LOCATION]
            for unit in in_database().values()] == [RIDGECREST]


def test_a_base_at_sea(california_areas):
    with pytest.raises(ValueError, match=qry.TOO_FAR):
        qry.add_unit({**NEW, qry.BASE_LOCATION: AT_SEA}, db=dbc.TEST_DB)
    assert in_database() == {}


@pytest.mark.parametrize('field', qry.FIELDS)
def test_every_field_is_needed(field):
    unit = {name: value for name, value in NEW.items() if name != field}
    with pytest.raises(ValueError):
        qry.add_unit(unit, db=dbc.TEST_DB)
    assert in_database() == {}


@pytest.mark.parametrize('change', BAD_CHANGES, ids=str)
def test_an_invalid_unit_is_not_stored(change):
    """Neither as a new one nor as a change."""
    stored = store()
    with pytest.raises(ValueError):
        qry.add_unit({**NEW, **change}, db=dbc.TEST_DB)
    with pytest.raises(ValueError):
        qry.update_unit(stored[qry.ID], change, db=dbc.TEST_DB)
    assert in_database() == {stored[qry.ID]: stored}


@pytest.mark.parametrize('fields', [[], *([field] for field in qry.FIELDS),
                                    qry.FIELDS], ids=str)
def test_an_update_changes_only_the_fields_given(fields):
    other, unit = store(), store()
    changes = {field: CHANGES[field] for field in fields}
    assert qry.update_unit(unit[qry.ID], changes, db=dbc.TEST_DB) is True
    assert in_database() == {other[qry.ID]: other,
                             unit[qry.ID]: {**unit, **changes}}


def test_delete_a_unit():
    kept, deleted = store(), store()
    assert qry.delete_unit(deleted[qry.ID], db=dbc.TEST_DB) is True
    assert in_database() == {kept[qry.ID]: kept}


@pytest.mark.parametrize('unit_id', [NOT_AN_ID, str(ObjectId())])
def test_an_id_with_no_unit(unit_id):
    """A malformed id, and a well-formed one no unit has."""
    stored = store()
    assert qry.get_unit(unit_id, db=dbc.TEST_DB) is None
    assert qry.update_unit(unit_id, CHANGES, db=dbc.TEST_DB) is False
    assert qry.delete_unit(unit_id, db=dbc.TEST_DB) is False
    assert in_database() == {stored[qry.ID]: stored}
