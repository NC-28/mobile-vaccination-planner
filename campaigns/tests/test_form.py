"""
Tests for the campaign form's description: what it says about a field has to
be true of the campaigns that are really accepted.
"""
import pytest

import areas.load as areas_load
import areas.query as areas_qry
import campaigns.form as form
import campaigns.query as qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import examples.form_filler as ff

COUNTS = (qry.AVAILABLE_DOSES, qry.MOBILE_UNITS, qry.MAX_SITES)


@pytest.fixture(scope='module')
def loaded_counties():
    """Load the counties into the test database, and drop them afterwards."""
    counties_load.load_counties(db=dbc.TEST_DB)
    yield
    dbc.drop(counties_qry.COUNTIES_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture
def fields(loaded_counties, no_campaigns):
    """The description of each field in the form, by its name."""
    return {field[ff.FLD_NM]: field for field in form.get_form(db=dbc.TEST_DB)}


def fill(field):
    """A value for a field, going only by its description."""
    if ff.DEFAULT in field:
        return field[ff.DEFAULT]
    if ff.CHOICES in field:
        return next(iter(field[ff.CHOICES]))
    # without a lowest value it takes any text, such as its own label
    return field.get(ff.LOW_VAL, field[ff.QSTN])


def add(fields, **changes):
    """Add a campaign filled in from the form, with some changes."""
    filled = {name: fill(field) for name, field in fields.items()}
    return qry.add_campaign({**filled, **changes}, db=dbc.TEST_DB)


def test_the_form_has_every_field(fields):
    assert tuple(fields) == qry.FIELDS
    assert add(fields)


def test_the_counties_to_choose_from(fields):
    """Those with areas, with their names in the Census file."""
    with_areas = {area[areas_qry.COUNTY_FIPS]
                  for area in areas_load.read_areas()}
    assert fields[qry.COUNTY_FIPS][ff.CHOICES] == {
        county[counties_qry.FIPS]: county[counties_qry.NAME]
        for county in counties_load.read_counties()
        if county[counties_qry.FIPS] in with_areas}


def test_the_objectives_to_choose_from(fields):
    assert tuple(fields[qry.OBJECTIVE][ff.CHOICES]) == qry.OBJECTIVES


def test_every_choice_is_accepted(fields):
    for name, field in fields.items():
        for choice in field.get(ff.CHOICES, {}):
            assert add(fields, **{name: choice})


@pytest.mark.parametrize('name', COUNTS)
def test_the_limits_are_the_real_ones(fields, name):
    """Whole numbers, from the lowest value up."""
    lowest = fields[name][ff.LOW_VAL]
    assert fields[name][ff.TYPECAST] == ff.INT
    assert add(fields, **{name: lowest})
    for value in (lowest - 1, lowest + 0.5):
        with pytest.raises(ValueError):
            add(fields, **{name: value})


def test_numbers_are_marked_as_numbers(fields):
    marked = {name for name, field in fields.items()
              if field.get(ff.INPUT_TYPE) == ff.NUMERIC}
    assert marked == {*COUNTS, qry.RADIUS_KM}
