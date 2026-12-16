"""
Describes the campaign form, so the frontend can build it from this instead
of repeating the fields. It has only the simple limits: query.py checks every
campaign, and has all the rules. It doesn't have the mobile units to choose
from either: they change too often, and GET /mobile-units has them. And it
leaves out the objective, which has only one value for now.
"""
import areas.query as areas_qry
import campaigns.query as qry
import candidate_sites.query as candidates_qry
import counties.query as counties_qry
import data.db_connect as dbc
import examples.form_filler as ff
from access.validation import DEFAULT_RADIUS_KM

NUMBER = {ff.INPUT_TYPE: ff.NUMERIC}
# At least 1: the API takes 0 too, but then nothing is planned
COUNT = {**NUMBER, ff.TYPECAST: ff.INT, ff.LOW_VAL: 1}
DATE = {ff.INPUT_TYPE: ff.DATE}
# On the field for the doses: how many of them a site takes, unless a planner
# gave it another capacity. With it, a page can tell how far the doses go.
DOSES_PER_SITE = 'doses_per_site'


def get_form(db=dbc.SE_DB) -> list:
    """
    Return a description of each field. Choices are given as the value to
    send -> the label to show. A date is like 2027-01-11, and a field for
    multiple values takes a list. Any other field with neither an input type
    nor choices takes text.
    """
    return [
        {ff.FLD_NM: qry.NAME, ff.QSTN: 'Name'},
        {ff.FLD_NM: qry.COUNTY_FIPS, ff.QSTN: 'County',
         ff.CHOICES: _counties(db)},
        {ff.FLD_NM: qry.AVAILABLE_DOSES, ff.QSTN: 'Available doses', **COUNT,
         DOSES_PER_SITE: candidates_qry.DEFAULT_CAPACITY},
        {ff.FLD_NM: qry.UNIT_IDS, ff.QSTN: 'Mobile units', ff.MULTI: True},
        {ff.FLD_NM: qry.FIRST_DAY, ff.QSTN: 'First day', **DATE},
        {ff.FLD_NM: qry.LAST_DAY, ff.QSTN: 'Last day', **DATE},
        {ff.FLD_NM: qry.RADIUS_KM, ff.QSTN: 'Radius (km)', **NUMBER,
         ff.DEFAULT: DEFAULT_RADIUS_KM},
    ]


def _counties(db):
    """The counties a campaign can be in, those with areas: code -> name."""
    with_areas = dbc.read_distinct(areas_qry.AREAS_COLLECTION,
                                   areas_qry.COUNTY_FIPS, db=db)
    counties = dbc.read(counties_qry.COUNTIES_COLLECTION, db=db,
                        filt={counties_qry.FIPS: {'$in': with_areas}})
    return {county[counties_qry.FIPS]: county[counties_qry.NAME]
            for county in counties}
