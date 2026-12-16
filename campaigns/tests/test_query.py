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
import deployments.query as deployments_qry
import mobile_units.query as units_qry
from access.optimizer import CAMPAIGN_ID
from data.checks import MAX_TEXT
from security.security import OWNER

ME, SOMEONE_ELSE = 'nihaal', 'nihaa'
NOT_AN_ID = 'not an id'
RESULTS, NEW_RESULTS = str(ObjectId()), str(ObjectId())  # deployment ids
DEMO_COUNTY = '36007'
# The mobile units, by their names. The last one can't be sent out.
UNIT, OTHER_UNIT, BROKEN_UNIT = (str(ObjectId()) for _ in range(3))
UNITS = {UNIT: 'Van 1', OTHER_UNIT: 'Van 2', BROKEN_UNIT: 'Van 3'}
NEW = {
    qry.NAME: 'Broome flu clinics',
    qry.COUNTY_FIPS: DEMO_COUNTY,
    qry.AVAILABLE_DOSES: 1000,
    qry.UNIT_IDS: [UNIT],
    qry.FIRST_DAY: '2027-01-11',
    qry.LAST_DAY: '2027-01-12',
    qry.RADIUS_KM: 5,
    qry.OBJECTIVE: qry.MAX_COVERAGE,
}
RENAMED = {qry.NAME: 'Broome autumn clinics'.ljust(MAX_TEXT, '.')}
AS_DRAFT = {qry.STATUS: lc.DRAFT, qry.DEPLOYMENT_ID: None}  # no results

# A valid change to every setting but the objective, which has one value
NEW_SETTINGS = {
    qry.COUNTY_FIPS: '36001',
    qry.AVAILABLE_DOSES: 2000,
    qry.UNIT_IDS: [OTHER_UNIT, UNIT],
    qry.FIRST_DAY: '2027-01-12',
    qry.LAST_DAY: '2027-01-15',
    qry.RADIUS_KM: 2.5,
}
EDITABLE = (lc.DRAFT, lc.OPTIMIZED, lc.APPROVED)
LOCKED = (lc.DEPLOYED, lc.ARCHIVED)

A_YEAR_LATER = '2028-01-12'  # 366 days after the first day
NOT_COUNTS = (-1, 1.5, True, '5', None, math.nan, math.inf, 2 ** 63)
NOT_RADII = (0, -1, True, '5', None, math.nan, math.inf, 1e307)
NOT_UNITS = (
    [], None, {}, 3, UNIT, [None], [5], [[UNIT]], [{'$ne': ''}], [NOT_AN_ID],
    [UNIT, str(ObjectId())], [UNIT, BROKEN_UNIT], [UNIT, UNIT],
    [UNIT, UNIT.upper()])  # the same id to MongoDB
NOT_DATES = ('20270111', '2027-02-30', '', None, 20270111, {'$gt': ''})
# Changes that each make a campaign invalid
BAD_CHANGES = [
    {qry.NAME: ' '},
    {qry.NAME: 5},
    {qry.NAME: 'x' * (MAX_TEXT + 1)},
    {qry.COUNTY_FIPS: int(DEMO_COUNTY)},
    {qry.COUNTY_FIPS: {'$eq': DEMO_COUNTY}},  # a MongoDB query that matches
    {qry.OBJECTIVE: 'fewest_miles'},
    {qry.OBJECTIVE: [qry.MAX_COVERAGE]},
    *({qry.AVAILABLE_DOSES: value} for value in NOT_COUNTS),
    *({qry.RADIUS_KM: value} for value in NOT_RADII),
    *({qry.UNIT_IDS: value} for value in NOT_UNITS),
    *({field: value} for field in (qry.FIRST_DAY, qry.LAST_DAY)
      for value in NOT_DATES),
    {qry.LAST_DAY: '2027-01-10'},  # before the first
    {qry.FIRST_DAY: '2027-01-13'},  # after the last
    {qry.LAST_DAY: '2028-01-13'},  # over a year later
    # only the server sets these, and the last three are no longer fields
    {qry.STATUS: lc.APPROVED},
    {qry.DEPLOYMENT_ID: RESULTS},
    {qry.ID: NOT_AN_ID},
    {OWNER: SOMEONE_ELSE},
    {OWNER: None},
    {'radius': 5},
    {'mobile_units': 3},
    {'max_sites': 6},
]


@pytest.fixture(autouse=True)
def stored_units(store_unit):
    for unit_id, name in UNITS.items():
        store_unit(unit_id, name, active=unit_id != BROKEN_UNIT)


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
    doc = {**NEW, qry.STATUS: status,
           qry.DEPLOYMENT_ID: None if status == lc.DRAFT else RESULTS}
    campaign_id = dbc.create(qry.CAMPAIGNS_COLLECTION, dict(doc),
                             db=dbc.TEST_DB).inserted_id
    return {**doc, qry.ID: str(campaign_id)}


def test_a_new_campaign_is_a_draft():
    campaign_id = qry.add_campaign(NEW, db=dbc.TEST_DB)
    added = {**NEW, **AS_DRAFT, qry.ID: campaign_id}
    assert in_database() == {campaign_id: added}
    assert qry.get_campaign(campaign_id, db=dbc.TEST_DB) == added


def test_get_campaigns():
    assert qry.get_campaigns(db=dbc.TEST_DB) == []
    stored = [store(status) for status in lc.STATE_TABLE]
    assert qry.get_campaigns(db=dbc.TEST_DB) == stored


@pytest.fixture
def own_units(store_unit):
    """A unit of each person's, by owner."""
    units = {ME: str(ObjectId()), SOMEONE_ELSE: str(ObjectId())}
    for owner, unit_id in units.items():
        store_unit(unit_id, f'The van of {owner}', owner=owner)
    return units


def test_the_campaigns_of_each_person(own_units):
    """Each has its owner, and the ones from before have none."""
    before = store()
    for owner, unit_id in own_units.items():
        campaign = {**NEW, qry.UNIT_IDS: [unit_id]}
        campaign_id = qry.add_campaign(campaign, owner, db=dbc.TEST_DB)
        added = {**campaign, **AS_DRAFT, OWNER: owner, qry.ID: campaign_id}
        assert in_database()[campaign_id] == added
        assert qry.get_campaigns(owner, db=dbc.TEST_DB) == [added]
    assert qry.get_campaigns(db=dbc.TEST_DB) == [before]


def test_a_campaign_only_sends_its_owners_units(own_units):
    """
    Someone else's is refused like one that isn't stored: the reason gives the
    id that was sent, and not its name. So is one that nobody owns.
    """
    mine, theirs = own_units[ME], own_units[SOMEONE_ELSE]
    campaign_id = qry.add_campaign({**NEW, qry.UNIT_IDS: [mine]}, ME,
                                   db=dbc.TEST_DB)
    campaign = qry.get_campaign(campaign_id, db=dbc.TEST_DB)
    unit, = qry.check_settings(campaign, ME, db=dbc.TEST_DB)
    assert unit[units_qry.ID] == mine
    for unit_id in (theirs, UNIT, str(ObjectId())):
        changes = {qry.UNIT_IDS: [mine, unit_id]}
        for refused in (
                lambda: qry.add_campaign({**NEW, **changes}, ME,
                                         db=dbc.TEST_DB),
                lambda: qry.update_campaign(campaign, changes,
                                            db=dbc.TEST_DB),
                lambda: qry.check_settings({**campaign, **changes}, ME,
                                           db=dbc.TEST_DB)):
            with pytest.raises(ValueError) as error:
                refused()
            assert str(error.value) == (
                f'{qry.UNIT_IDS} {qry.CANNOT_GO}: {[unit_id]}')
    assert in_database() == {campaign_id: campaign}


def test_an_edit_keeps_the_owner(own_units):
    """So does an action, and no edit can change it, not even to itself."""
    campaign_id = qry.add_campaign({**NEW, qry.UNIT_IDS: [own_units[ME]]}, ME,
                                   db=dbc.TEST_DB)
    campaign = qry.get_campaign(campaign_id, db=dbc.TEST_DB)
    for owner in (ME, SOMEONE_ELSE):
        with pytest.raises(ValueError):
            qry.update_campaign(campaign, {OWNER: owner}, db=dbc.TEST_DB)
    campaign = qry.update_campaign(campaign, RENAMED, db=dbc.TEST_DB)
    campaign = qry.apply_action(campaign, lc.ARCHIVE, db=dbc.TEST_DB)
    assert campaign[OWNER] == ME
    assert in_database() == {campaign_id: campaign}


def test_how_many_campaigns_an_account_can_have(own_units):
    def add(owner):
        return qry.add_campaign({**NEW, qry.UNIT_IDS: [own_units[owner]]},
                                owner, db=dbc.TEST_DB)
    for _ in range(qry.MAX_CAMPAIGNS):
        add(ME)
    stored = in_database()
    with pytest.raises(ValueError, match=str(qry.MAX_CAMPAIGNS)):
        add(ME)
    assert in_database() == stored
    assert add(SOMEONE_ELSE)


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


@pytest.mark.parametrize('limit', [
    RENAMED, {qry.AVAILABLE_DOSES: 0}, {qry.LAST_DAY: NEW[qry.FIRST_DAY]},
    {qry.LAST_DAY: A_YEAR_LATER}], ids=str)
def test_the_limits_themselves_are_allowed(limit):
    campaign = {**NEW, **limit}
    campaign_id = qry.add_campaign(campaign, db=dbc.TEST_DB)
    assert in_database() == {campaign_id: {
        **campaign, **AS_DRAFT, qry.ID: campaign_id}}


def test_the_objective_can_be_left_out():
    campaign = {field: value for field, value in NEW.items()
                if field != qry.OBJECTIVE}
    campaign_id = qry.add_campaign(campaign, db=dbc.TEST_DB)
    assert in_database() == {campaign_id: {
        **NEW, **AS_DRAFT, qry.ID: campaign_id}}


@pytest.mark.parametrize('field', [
    field for field in qry.FIELDS if field != qry.OBJECTIVE])
def test_every_other_field_is_needed(field):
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
    """The old results no longer apply. Other campaigns keep theirs."""
    other, campaign = store(status), store(status)
    change = {field: NEW_SETTINGS[field]}
    updated = qry.update_campaign(campaign, change, db=dbc.TEST_DB)
    assert updated == {**campaign, **change, **AS_DRAFT}
    assert in_database() == {other[qry.ID]: other, campaign[qry.ID]: updated}


@pytest.mark.parametrize('status', EDITABLE)
@pytest.mark.parametrize('change', [RENAMED, NEW, {}],
                         ids=['renamed', 'the same values', 'nothing'])
def test_other_edits_keep_the_status_and_results(status, change):
    """The results still apply."""
    campaign = store(status)
    updated = qry.update_campaign(campaign, change, db=dbc.TEST_DB)
    assert updated == {**campaign, **change}
    assert in_database() == {campaign[qry.ID]: updated}


def break_down(unit_id):
    dbc.update(units_qry.UNITS_COLLECTION, dbc.id_filter(unit_id),
               {units_qry.ACTIVE: False}, db=dbc.TEST_DB)
    return UNITS[unit_id]


def delete(unit_id):
    dbc.delete(units_qry.UNITS_COLLECTION, dbc.id_filter(unit_id),
               db=dbc.TEST_DB)
    return unit_id  # nothing else is left to name it by


@pytest.mark.parametrize('lose', [break_down, delete])
def test_a_campaign_with_a_unit_that_cannot_go_anymore(lose):
    """
    It can be renamed, approved and edited. But the optimizer needs another
    choice of units, and the reason says which one is the problem.
    """
    campaign = store(lc.OPTIMIZED)
    name = lose(UNIT)
    campaign = qry.update_campaign(campaign, RENAMED, db=dbc.TEST_DB)
    campaign = qry.apply_action(campaign, lc.APPROVE, db=dbc.TEST_DB)
    campaign = qry.update_campaign(campaign, {qry.AVAILABLE_DOSES: 2000},
                                   db=dbc.TEST_DB)
    with pytest.raises(ValueError, match=name):
        qry.check_settings(campaign, db=dbc.TEST_DB)
    with pytest.raises(ValueError, match=name):
        qry.update_campaign(campaign, {qry.UNIT_IDS: [UNIT, OTHER_UNIT]},
                            db=dbc.TEST_DB)
    campaign = qry.update_campaign(campaign, {qry.UNIT_IDS: [OTHER_UNIT]},
                                   db=dbc.TEST_DB)
    assert in_database() == {campaign[qry.ID]: campaign}
    unit, = qry.check_settings(campaign, db=dbc.TEST_DB)
    assert unit[units_qry.ID] == OTHER_UNIT


def test_the_units_of_a_campaign():
    """In its own order, as the mobile units collection has them."""
    units = qry.check_settings({**NEW, **NEW_SETTINGS}, db=dbc.TEST_DB)
    stored = {unit[units_qry.ID]: unit
              for unit in units_qry.get_units(db=dbc.TEST_DB)}
    assert units == [stored[unit_id]
                     for unit_id in NEW_SETTINGS[qry.UNIT_IDS]]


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
    """
    And a campaign that's a draft again has no results. test_lifecycle.py
    checks the table itself, and test_save_results() optimizing.
    """
    actions = {action for row in lc.STATE_TABLE.values() for action in row}
    for action in actions - {lc.OPTIMIZE}:
        campaign = store(status)
        if action in lc.STATE_TABLE[status]:
            updated = qry.apply_action(campaign, action, db=dbc.TEST_DB)
            after = lc.STATE_TABLE[status][action]
            assert updated == {**campaign, qry.STATUS: after,
                               **(AS_DRAFT if after == lc.DRAFT else {})}
            assert in_database()[campaign[qry.ID]] == updated
        else:
            with pytest.raises(lc.ConflictError):
                qry.apply_action(campaign, action, db=dbc.TEST_DB)
            assert in_database()[campaign[qry.ID]] == campaign


def test_a_campaign_is_not_optimized_without_its_results():
    campaign = store()
    with pytest.raises(ValueError):
        qry.apply_action(campaign, lc.OPTIMIZE, db=dbc.TEST_DB)
    assert in_database() == {campaign[qry.ID]: campaign}


@pytest.mark.parametrize('status', lc.STATE_TABLE)
def test_save_results(status):
    """In place of any earlier ones, if the status allows optimizing."""
    other, campaign = store(status), store(status)
    expected = campaign
    if lc.OPTIMIZE in lc.STATE_TABLE[status]:
        expected = {**campaign, qry.STATUS: lc.OPTIMIZED,
                    qry.DEPLOYMENT_ID: NEW_RESULTS}
        assert qry.save_results(campaign, NEW_RESULTS,
                                db=dbc.TEST_DB) == expected
    else:
        with pytest.raises(lc.ConflictError):
            qry.save_results(campaign, NEW_RESULTS, db=dbc.TEST_DB)
    assert in_database() == {other[qry.ID]: other, campaign[qry.ID]: expected}


def someone_renames(campaign):
    qry.update_campaign(campaign, RENAMED, db=dbc.TEST_DB)


def someone_changes_the_doses(campaign):
    qry.update_campaign(campaign, {qry.AVAILABLE_DOSES: 2000}, db=dbc.TEST_DB)


def someone_optimizes(campaign):
    qry.save_results(campaign, NEW_RESULTS, db=dbc.TEST_DB)


def someone_deletes(campaign):
    qry.delete_campaign(campaign[qry.ID], db=dbc.TEST_DB)


@pytest.mark.parametrize('first', [
    someone_renames, someone_changes_the_doses, someone_optimizes,
    someone_deletes])
def test_someone_else_changed_it_first(first):
    """Their change is kept, whatever the late one is."""
    campaign = store()
    first(campaign)
    kept = in_database()
    with pytest.raises(lc.ConflictError):
        qry.update_campaign(campaign, {qry.LAST_DAY: A_YEAR_LATER},
                            db=dbc.TEST_DB)
    with pytest.raises(lc.ConflictError):
        qry.apply_action(campaign, lc.ARCHIVE, db=dbc.TEST_DB)
    with pytest.raises(lc.ConflictError):
        qry.save_results(campaign, RESULTS, db=dbc.TEST_DB)
    assert in_database() == kept


def test_someone_else_optimized_it_again():
    """Only the results differ, but they aren't the ones being approved."""
    campaign = store(lc.OPTIMIZED)
    someone_optimizes(campaign)
    kept = in_database()
    with pytest.raises(lc.ConflictError):
        qry.apply_action(campaign, lc.APPROVE, db=dbc.TEST_DB)
    assert in_database() == kept


@pytest.mark.parametrize('save', [
    lambda campaign: qry.update_campaign(campaign, RENAMED, db=dbc.TEST_DB),
    lambda campaign: qry.apply_action(campaign, lc.ARCHIVE, db=dbc.TEST_DB),
    lambda campaign: qry.save_results(campaign, RESULTS, db=dbc.TEST_DB),
], ids=['edit', 'action', 'results'])
def test_a_campaign_stored_before_there_were_results(save):
    """It has no deployment_id, and can still be changed."""
    doc = {**NEW, qry.STATUS: lc.DRAFT}
    campaign_id = str(dbc.create(qry.CAMPAIGNS_COLLECTION, doc,
                                 db=dbc.TEST_DB).inserted_id)
    saved = save(qry.get_campaign(campaign_id, db=dbc.TEST_DB))
    assert in_database() == {campaign_id: saved}


def add_deployments(campaign):
    """Store results and a scenario for a campaign."""
    for is_scenario in (False, True):
        dbc.create(deployments_qry.DEPLOYMENTS_COLLECTION,
                   {CAMPAIGN_ID: campaign[qry.ID],
                    deployments_qry.IS_SCENARIO: is_scenario}, db=dbc.TEST_DB)


def with_deployments():
    """The campaign each stored deployment is for."""
    return [deployment[CAMPAIGN_ID] for deployment in dbc.read(
        deployments_qry.DEPLOYMENTS_COLLECTION, db=dbc.TEST_DB)]


@pytest.mark.parametrize('change, kept', [
    (lambda campaign: qry.update_campaign(campaign, RENAMED,
                                          db=dbc.TEST_DB), True),
    (lambda campaign: qry.apply_action(campaign, lc.APPROVE,
                                       db=dbc.TEST_DB), True),
    (lambda campaign: qry.update_campaign(
        campaign, {qry.AVAILABLE_DOSES: 2000}, db=dbc.TEST_DB), False),
    (lambda campaign: qry.apply_action(campaign, lc.REOPEN,
                                       db=dbc.TEST_DB), False),
    (lambda campaign: qry.save_results(campaign, NEW_RESULTS,
                                       db=dbc.TEST_DB), False),
], ids=['renamed', 'approved', 'edited', 'reopened', 'optimized again'])
def test_results_go_once_the_campaign_has_no_use_for_them(change, kept):
    """Its scenarios stay, and so do the results of others."""
    campaign = store(lc.OPTIMIZED)
    add_deployments(campaign)  # others
    others = dbc.read(deployments_qry.DEPLOYMENTS_COLLECTION, db=dbc.TEST_DB,
                      no_id=False)
    dbc.create(deployments_qry.DEPLOYMENTS_COLLECTION, {
        dbc.MONGO_ID: ObjectId(RESULTS), CAMPAIGN_ID: campaign[qry.ID]},
        db=dbc.TEST_DB)
    change(campaign)
    left = dbc.read(deployments_qry.DEPLOYMENTS_COLLECTION, db=dbc.TEST_DB,
                    no_id=False)
    assert left[:len(others)] == others
    assert [doc[dbc.MONGO_ID] for doc in left[len(others):]] == (
        [RESULTS] if kept else [])


def test_a_late_change_deletes_no_results():
    """Someone else has optimized it again, so those are the current ones."""
    campaign = store(lc.OPTIMIZED)
    someone_optimizes(campaign)
    dbc.create(deployments_qry.DEPLOYMENTS_COLLECTION,
               {dbc.MONGO_ID: ObjectId(RESULTS)}, db=dbc.TEST_DB)
    with pytest.raises(lc.ConflictError):
        qry.apply_action(campaign, lc.REOPEN, db=dbc.TEST_DB)
    assert dbc.read(deployments_qry.DEPLOYMENTS_COLLECTION, db=dbc.TEST_DB)


@pytest.mark.parametrize('typed', [str.lower, str.upper])
def test_delete_a_campaign(typed):
    """
    Whatever its status, with its own deployments and no others. An id
    typed in capitals is the same one.
    """
    stored = [store(status) for status in lc.STATE_TABLE]
    for campaign in stored:
        add_deployments(campaign)
    while stored:
        campaign = stored.pop()
        assert qry.delete_campaign(typed(campaign[qry.ID]),
                                   db=dbc.TEST_DB) is True
        assert in_database() == {other[qry.ID]: other for other in stored}
        assert with_deployments() == [
            other[qry.ID] for other in stored for _ in range(2)]


def test_deleting_a_campaign_stops_halfway(monkeypatch):
    """
    Then the campaign is gone, not left without its results, and deleting
    it again deletes them too.
    """
    campaign = store(lc.OPTIMIZED)
    add_deployments(campaign)

    def stop(*args, **kwargs):
        raise InterruptedError
    with monkeypatch.context() as halfway:
        halfway.setattr(deployments_qry, 'delete_deployments', stop)
        with pytest.raises(InterruptedError):
            qry.delete_campaign(campaign[qry.ID], db=dbc.TEST_DB)
    assert in_database() == {}
    assert with_deployments()
    assert qry.delete_campaign(campaign[qry.ID], db=dbc.TEST_DB) is False
    assert with_deployments() == []


@pytest.mark.parametrize('campaign_id', [NOT_AN_ID, str(ObjectId())])
def test_an_id_with_no_campaign(campaign_id):
    """A malformed id, and a well-formed one no campaign has."""
    campaign = store()
    assert qry.get_campaign(campaign_id, db=dbc.TEST_DB) is None
    assert qry.delete_campaign(campaign_id, db=dbc.TEST_DB) is False
    assert in_database() == {campaign[qry.ID]: campaign}
