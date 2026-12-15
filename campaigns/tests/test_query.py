"""
Tests for storing campaigns, on the real MongoDB. What is stored is read
directly from the database, not through the functions being tested.
"""
import math

import pytest
from bson import ObjectId

import areas.load as areas_load
import areas.query as areas_qry
import campaigns.lifecycle as lc
import campaigns.query as qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
from access.optimizer import optimize

NOT_AN_ID = 'not an id'
DEMO_COUNTY = '36007'
NEW = {
    qry.NAME: 'Broome flu clinics',
    qry.COUNTY_FIPS: DEMO_COUNTY,
    qry.AVAILABLE_DOSES: 1000,
    qry.MOBILE_UNITS: 3,
    qry.MAX_SITES: 4,
    qry.RADIUS_KM: 5,
    qry.OBJECTIVE: qry.MAX_COVERAGE,
}
RENAMED = {qry.NAME: 'Broome autumn clinics'}

# A valid change to every setting but the objective, which has one value
NEW_SETTINGS = {
    qry.COUNTY_FIPS: '36001',
    qry.AVAILABLE_DOSES: 2000,
    qry.MOBILE_UNITS: 5,
    qry.MAX_SITES: 6,
    qry.RADIUS_KM: 2.5,
}
EDITABLE = (lc.DRAFT, lc.OPTIMIZED, lc.APPROVED)
LOCKED = (lc.DEPLOYED, lc.ARCHIVED)

COUNTS = (qry.AVAILABLE_DOSES, qry.MOBILE_UNITS, qry.MAX_SITES)
NOT_COUNTS = (-1, 1.5, True, '5', None, math.nan, math.inf, 2 ** 63)
NOT_RADII = (0, -1, True, '5', None, math.nan, math.inf, 1e307)
# Changes that each make a campaign invalid
BAD_CHANGES = [
    {qry.NAME: ' '},
    {qry.NAME: 5},
    {qry.COUNTY_FIPS: int(DEMO_COUNTY)},
    {qry.COUNTY_FIPS: {'$eq': DEMO_COUNTY}},  # a MongoDB query that matches
    {qry.OBJECTIVE: 'fewest_miles'},
    {qry.OBJECTIVE: [qry.MAX_COVERAGE]},
    *({field: value} for field in COUNTS for value in NOT_COUNTS),
    *({qry.RADIUS_KM: value} for value in NOT_RADII),
    # only the server sets these, and the last is no longer a field
    {qry.STATUS: lc.APPROVED},
    {qry.ID: NOT_AN_ID},
    {'radius': 5},
]

pytestmark = pytest.mark.usefixtures('no_campaigns')


def in_database():
    """Every stored campaign by id, in the form the queries return."""
    campaigns = {}
    for doc in dbc.read(qry.CAMPAIGNS_COLLECTION, db=dbc.TEST_DB,
                        no_id=False):
        campaign_id = doc.pop(dbc.MONGO_ID)
        campaigns[campaign_id] = {**doc, qry.ID: campaign_id}
    return campaigns


def store(status=lc.DRAFT):
    """Store a campaign directly, and return it as it would be read."""
    doc = {**NEW, qry.STATUS: status}
    campaign_id = dbc.create(qry.CAMPAIGNS_COLLECTION, dict(doc),
                             db=dbc.TEST_DB).inserted_id
    return {**doc, qry.ID: str(campaign_id)}


def test_a_new_campaign_is_a_draft():
    campaign_id = qry.add_campaign(NEW, db=dbc.TEST_DB)
    added = {**NEW, qry.STATUS: lc.DRAFT, qry.ID: campaign_id}
    assert in_database() == {campaign_id: added}
    assert qry.get_campaign(campaign_id, db=dbc.TEST_DB) == added


def test_get_campaigns():
    assert qry.get_campaigns(db=dbc.TEST_DB) == []
    stored = [store(status) for status in lc.STATE_TABLE]
    assert qry.get_campaigns(db=dbc.TEST_DB) == stored


def test_only_counties_with_areas_are_accepted():
    """Every New York county, and one from another state."""
    with_areas = {area[areas_qry.COUNTY_FIPS]
                  for area in areas_load.read_areas()}
    for county in with_areas:
        qry.add_campaign({**NEW, qry.COUNTY_FIPS: county}, db=dbc.TEST_DB)
    stored = [campaign[qry.COUNTY_FIPS] for campaign in in_database().values()]
    assert sorted(stored) == sorted(with_areas)
    elsewhere = next(county[counties_qry.FIPS]
                     for county in counties_load.read_counties()
                     if county[counties_qry.FIPS] not in with_areas)
    with pytest.raises(ValueError):
        qry.add_campaign({**NEW, qry.COUNTY_FIPS: elsewhere}, db=dbc.TEST_DB)


def test_counts_can_be_zero():
    campaign = {**NEW, **{field: 0 for field in COUNTS}}
    campaign_id = qry.add_campaign(campaign, db=dbc.TEST_DB)
    assert in_database()[campaign_id] == {
        **campaign, qry.STATUS: lc.DRAFT, qry.ID: campaign_id}


@pytest.mark.parametrize('field', qry.FIELDS)
def test_every_field_is_needed(field):
    campaign = {name: value for name, value in NEW.items() if name != field}
    with pytest.raises(ValueError):
        qry.add_campaign(campaign, db=dbc.TEST_DB)
    assert in_database() == {}


@pytest.mark.parametrize('change', BAD_CHANGES, ids=str)
def test_an_invalid_campaign_is_not_stored(change):
    campaign = store()
    with pytest.raises(ValueError):
        qry.add_campaign({**NEW, **change}, db=dbc.TEST_DB)
    with pytest.raises(ValueError):
        qry.update_campaign(campaign, change, db=dbc.TEST_DB)
    assert in_database() == {campaign[qry.ID]: campaign}


def test_every_setting_is_tested_below():
    assert set(NEW_SETTINGS) == set(qry.SETTINGS) - {qry.OBJECTIVE}


@pytest.mark.parametrize('status', EDITABLE)
@pytest.mark.parametrize('field', NEW_SETTINGS)
def test_changing_a_setting_makes_a_draft(status, field):
    """The old results no longer apply. Other campaigns stay as they are."""
    other, campaign = store(status), store(status)
    change = {field: NEW_SETTINGS[field]}
    updated = qry.update_campaign(campaign, change, db=dbc.TEST_DB)
    assert updated == {**campaign, **change, qry.STATUS: lc.DRAFT}
    assert in_database() == {other[qry.ID]: other, campaign[qry.ID]: updated}


@pytest.mark.parametrize('status', EDITABLE)
@pytest.mark.parametrize('change', [RENAMED, NEW, {}],
                         ids=['renamed', 'the same values', 'nothing'])
def test_other_edits_keep_the_status(status, change):
    """The results still apply."""
    campaign = store(status)
    updated = qry.update_campaign(campaign, change, db=dbc.TEST_DB)
    assert updated == {**campaign, **change}
    assert in_database() == {campaign[qry.ID]: updated}


@pytest.mark.parametrize('status', LOCKED)
@pytest.mark.parametrize('change', [NEW_SETTINGS, RENAMED, {}],
                         ids=['settings', 'renamed', 'nothing'])
def test_a_locked_campaign_cannot_be_edited(status, change):
    campaign = store(status)
    with pytest.raises(lc.ConflictError):
        qry.update_campaign(campaign, change, db=dbc.TEST_DB)
    assert in_database() == {campaign[qry.ID]: campaign}


@pytest.mark.parametrize('status', ['draft', None])
def test_a_campaign_with_a_bad_status_is_left_alone(status):
    """The API never stores one, but someone could by hand."""
    campaign = store(status)
    with pytest.raises(lc.ConflictError):
        qry.update_campaign(campaign, RENAMED, db=dbc.TEST_DB)
    with pytest.raises(lc.ConflictError):
        qry.apply_action(campaign, lc.ARCHIVE, db=dbc.TEST_DB)
    assert in_database() == {campaign[qry.ID]: campaign}


@pytest.mark.parametrize('status', lc.STATE_TABLE)
def test_actions_change_only_the_status(status):
    """test_lifecycle.py checks the table itself."""
    actions = {action for row in lc.STATE_TABLE.values() for action in row}
    for action in actions:
        campaign = store(status)
        if action in lc.STATE_TABLE[status]:
            updated = qry.apply_action(campaign, action, db=dbc.TEST_DB)
            assert updated == {**campaign,
                               qry.STATUS: lc.STATE_TABLE[status][action]}
            assert in_database()[campaign[qry.ID]] == updated
        else:
            with pytest.raises(lc.ConflictError):
                qry.apply_action(campaign, action, db=dbc.TEST_DB)
            assert in_database()[campaign[qry.ID]] == campaign


def someone_renames(campaign):
    qry.update_campaign(campaign, RENAMED, db=dbc.TEST_DB)


def someone_changes_the_doses(campaign):
    qry.update_campaign(campaign, {qry.AVAILABLE_DOSES: 2000}, db=dbc.TEST_DB)


def someone_optimizes(campaign):
    qry.apply_action(campaign, lc.OPTIMIZE, db=dbc.TEST_DB)


def someone_deletes(campaign):
    qry.delete_campaign(campaign[qry.ID], db=dbc.TEST_DB)


@pytest.mark.parametrize('first', [
    someone_renames, someone_changes_the_doses, someone_optimizes,
    someone_deletes])
def test_someone_else_changed_it_first(first):
    """Their change is kept, whether the late one is an edit or an action."""
    campaign = store()
    first(campaign)
    kept = in_database()
    with pytest.raises(lc.ConflictError):
        qry.update_campaign(campaign, {qry.MAX_SITES: 9}, db=dbc.TEST_DB)
    with pytest.raises(lc.ConflictError):
        qry.apply_action(campaign, lc.ARCHIVE, db=dbc.TEST_DB)
    assert in_database() == kept


def test_delete_a_campaign():
    """Whatever its status."""
    stored = [store(status) for status in lc.STATE_TABLE]
    while stored:
        campaign = stored.pop()
        assert qry.delete_campaign(campaign[qry.ID], db=dbc.TEST_DB) is True
        assert in_database() == {other[qry.ID]: other for other in stored}


@pytest.mark.parametrize('campaign_id', [NOT_AN_ID, str(ObjectId())])
def test_an_id_with_no_campaign(campaign_id):
    """A malformed id, and a well-formed one no campaign has."""
    campaign = store()
    assert qry.get_campaign(campaign_id, db=dbc.TEST_DB) is None
    assert qry.delete_campaign(campaign_id, db=dbc.TEST_DB) is False
    assert in_database() == {campaign[qry.ID]: campaign}


def test_the_optimizer_takes_a_stored_campaign():
    """docs/access_contract.md, on the demo county's real areas."""
    campaign_id = qry.add_campaign(NEW, db=dbc.TEST_DB)
    campaign = qry.get_campaign(campaign_id, db=dbc.TEST_DB)
    areas = areas_qry.get_access_areas(DEMO_COUNTY, db=dbc.TEST_DB)
    # one candidate site, at the biggest area
    biggest = max(areas, key=lambda area: area[areas_qry.POPULATION])
    site = {'id': 'site', 'capacity': 250,
            dbc.LOCATION: biggest[dbc.LOCATION]}
    result = optimize(campaign, areas, providers=[], candidates=[site])
    assert result['campaign_id'] == campaign_id
    assert [pick['site_id'] for pick in result['selected_sites']] == ['site']
    metrics = result['metrics']
    assert (metrics['doses_allocated'] + metrics['doses_unused']
            == NEW[qry.AVAILABLE_DOSES])
