"""
Tests for optimizing stored campaigns, and scenarios of them, on the real
areas and sites. The right answer is worked out separately, from MongoDB's
own distances and day by day.
"""
from datetime import date, timedelta

import pytest
from bson import ObjectId

import areas.query as areas_qry
import campaigns.form as form
import campaigns.lifecycle as lc
import campaigns.query as campaigns_qry
import candidate_sites.query as candidates_qry
import data.db_connect as dbc
import deployments.optimize as opt
import deployments.query as qry
import examples.form_filler as ff
import mobile_units.query as units_qry
import vaccination_sites.query as sites_qry
from access.optimizer import (CAMPAIGN_ID, SELECTED_SITES, SITE_ID,
                              UNAVAILABLE_SITE_IDS, simulate)
from campaigns.query import (AVAILABLE_DOSES, COUNTY_FIPS, DEPLOYMENT_ID,
                             FIRST_DAY, LAST_DAY, NAME, OBJECTIVE, RADIUS_KM,
                             STATUS, UNIT_IDS)
from data.checks import DAYS, END, START
from security.security import OWNER

ME, SOMEONE_ELSE = 'nihaal', 'nihaa'
DEMO_COUNTY, OTHER_COUNTY = '36007', '36001'
NOT_A_COUNTY = '00000'
(VAN_1, VAN_2, VAN_3, WEEKEND_VAN, SMALL_VAN, BROKEN_VAN) = (
    str(ObjectId()) for _ in range(6))
# What's special about each: see store_unit()
UNITS = {
    VAN_1: {}, VAN_2: {}, VAN_3: {},
    WEEKEND_VAN: {units_qry.OPERATING_WINDOW: {
        DAYS: ['Sun', 'Sat'], START: '10:00', END: '14:00'}},
    SMALL_VAN: {units_qry.DOSE_CAPACITY: 400},
    BROKEN_VAN: {units_qry.ACTIVE: False},
}
MONDAY, TUESDAY, FRIDAY, SATURDAY, NEXT_SUNDAY = (
    '2027-01-11', '2027-01-12', '2027-01-15', '2027-01-16', '2027-01-24')
NEW = {
    NAME: 'Broome flu clinics',
    COUNTY_FIPS: DEMO_COUNTY,
    AVAILABLE_DOSES: 1500,
    UNIT_IDS: [VAN_1, VAN_2, VAN_3],
    FIRST_DAY: MONDAY,
    LAST_DAY: TUESDAY,
    RADIUS_KM: 5,
    OBJECTIVE: campaigns_qry.MAX_COVERAGE,
}
SETTINGS = {**{field: NEW[field] for field in campaigns_qry.SETTINGS},
            UNAVAILABLE_SITE_IDS: []}


@pytest.fixture(autouse=True)
def stored_units(no_campaigns, store_unit):
    for unit_id, special in UNITS.items():
        store_unit(unit_id, **special)


def in_database():
    """Every stored campaign and deployment, each by its id."""
    return [{doc.pop(dbc.MONGO_ID): doc for doc in dbc.read(
                collection, db=dbc.TEST_DB, no_id=False)}
            for collection in (campaigns_qry.CAMPAIGNS_COLLECTION,
                               qry.DEPLOYMENTS_COLLECTION)]


def by_id(*docs):
    """What in_database() should have for documents as the queries return."""
    return {doc[qry.ID]: {field: value for field, value in doc.items()
                          if field != qry.ID} for doc in docs}


def store(status=lc.DRAFT, **changes):
    """Store a campaign directly, and return it as it would be read."""
    results = None if status == lc.DRAFT else str(ObjectId())
    doc = {**NEW, **changes, STATUS: status, DEPLOYMENT_ID: results}
    campaign_id = dbc.create(campaigns_qry.CAMPAIGNS_COLLECTION, dict(doc),
                             db=dbc.TEST_DB).inserted_id
    return {**doc, campaigns_qry.ID: str(campaign_id)}


def can_do(campaign):
    """
    How many sites the campaign's units can visit, one each on every day they
    work, and how many doses they can give, as much as it has.
    """
    units = [dbc.read_one(units_qry.UNITS_COLLECTION, dbc.id_filter(unit_id),
                          db=dbc.TEST_DB) for unit_id in campaign[UNIT_IDS]]
    visits, day = 0, date.fromisoformat(campaign[FIRST_DAY])
    while day <= date.fromisoformat(campaign[LAST_DAY]):
        visits += sum(f'{day:%a}' in unit[units_qry.OPERATING_WINDOW][DAYS]
                      for unit in units)
        day += timedelta(1)
    return visits, min(campaign[AVAILABLE_DOSES], sum(
        unit[units_qry.DOSE_CAPACITY] for unit in units))


def check(result, campaign):
    """
    Work the results out again, and check that each chosen site reached the
    most people still without access, and that it didn't stop too soon.
    For a scenario, the campaign has its changes. Of the sites people added,
    only its owner's count.
    """
    def within(collection, doc):
        return dbc.read_within(collection, doc[dbc.LOCATION],
                               campaign[RADIUS_KM], db=dbc.TEST_DB)

    def counts(site):
        return site.get(OWNER) in (None, campaign.get(OWNER))

    def count(area_ids):
        return sum(people[area_id] for area_id in area_ids)

    def most_left():
        return max(count(area_ids - covered) for area_ids in reach.values())

    in_county = {areas_qry.COUNTY_FIPS: campaign[COUNTY_FIPS]}
    areas = dbc.read(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB,
                     filt=in_county)
    people = {area[areas_qry.GEOID]: area[areas_qry.TARGET_POPULATION]
              for area in areas}
    covered = {area[areas_qry.GEOID] for area in areas
               if any(site[sites_qry.ACTIVE] and counts(site)
                      for site in within(sites_qry.SITES_COLLECTION, area))}
    reach, stored = {}, {}
    for site in dbc.read(candidates_qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB,
                         no_id=False, filt=in_county):
        if not counts(site):
            continue
        nearby = within(areas_qry.AREAS_COLLECTION, site)
        reach[site[dbc.MONGO_ID]] = set(people) & {
            area[areas_qry.GEOID] for area in nearby}
        stored[site[dbc.MONGO_ID]] = site
    for site_id in campaign.get(UNAVAILABLE_SITE_IDS, []):
        del reach[site_id]

    before = count(covered)
    limit, doses = can_do(campaign)
    doses_left = doses
    picks = result[SELECTED_SITES]
    for pick in picks:
        site = stored[pick[SITE_ID]]
        for field in (candidates_qry.NAME, candidates_qry.ADDRESS,
                      dbc.LOCATION):
            assert pick[field] == site[field]
        new = reach[pick[SITE_ID]] - covered
        assert pick['new_area_ids'] == sorted(new)
        assert pick['gain'] == count(new) == most_left()
        assert pick['doses'] == min(
            count(new), site[candidates_qry.CAPACITY], doses_left)
        covered |= new
        doses_left -= pick['doses']
    assert len(picks) <= limit
    assert len(picks) == limit or not doses_left or not most_left()
    assert result['metrics'] == {
        'baseline_coverage_pct': round(100 * before / count(people), 2),
        'post_coverage_pct': round(100 * count(covered) / count(people), 2),
        'additional_population': count(covered) - before,
        'doses_allocated': doses - doses_left,
        'doses_unused': campaign[AVAILABLE_DOSES] - doses + doses_left,
        'sites_selected': len(picks),
    }


@pytest.mark.parametrize('changes', [
    {}, {RADIUS_KM: 1}, {RADIUS_KM: 2.5}, {RADIUS_KM: 10},
    {UNIT_IDS: [VAN_1, VAN_2]}, {UNIT_IDS: [VAN_1]}, {LAST_DAY: MONDAY},
    {UNIT_IDS: [WEEKEND_VAN]}, {UNIT_IDS: [WEEKEND_VAN], LAST_DAY: SATURDAY},
    {UNIT_IDS: [VAN_1, WEEKEND_VAN], LAST_DAY: NEXT_SUNDAY},
    # the units carry less than the campaign has
    {UNIT_IDS: [VAN_1, VAN_2], LAST_DAY: FRIDAY}, {UNIT_IDS: [SMALL_VAN]},
    {AVAILABLE_DOSES: 3000, LAST_DAY: FRIDAY},
    {AVAILABLE_DOSES: 400}, {AVAILABLE_DOSES: 0}, {COUNTY_FIPS: OTHER_COUNTY},
], ids=str)
def test_the_results_are_right(changes):
    campaign = store(**changes)
    check(opt.optimize_campaign(campaign, db=dbc.TEST_DB), campaign)


def test_every_unit_and_every_day_count():
    """What the demo changes: each one less means fewer people."""
    reached = [opt.optimize_campaign(store(**changes), db=dbc.TEST_DB)
               ['metrics']['additional_population'] for changes in (
                   {}, {UNIT_IDS: [VAN_1, VAN_2]}, {LAST_DAY: MONDAY},
                   {UNIT_IDS: [VAN_1]})]
    assert reached == sorted(set(reached), reverse=True)


@pytest.fixture(scope='module')
def doses_field(loaded_places):
    """What the campaign form says about the doses."""
    return next(field for field in form.get_form(db=dbc.TEST_DB)
                if field[ff.FLD_NM] == AVAILABLE_DOSES)


def test_the_form_asks_for_the_least_that_plans_something(doses_field):
    lowest = doses_field[ff.LOW_VAL]
    for doses, sites in ((lowest, 1), (lowest - 1, 0)):
        results = opt.optimize_campaign(store(**{AVAILABLE_DOSES: doses}),
                                        db=dbc.TEST_DB)
        assert len(results[SELECTED_SITES]) == sites


@pytest.mark.parametrize('radius', [1, 5])
@pytest.mark.parametrize('doses', [1, 250, 251, 1000, 1400, 1500, 1600])
def test_how_far_the_form_says_the_doses_go(doses_field, doses, radius):
    """
    A site takes so many, and the last one what's left. No plan has more sites
    than that, and this one could, with twice as many days as it needs.
    """
    results = opt.optimize_campaign(
        store(**{AVAILABLE_DOSES: doses, RADIUS_KM: radius,
                 UNIT_IDS: [VAN_1, VAN_2, VAN_3, SMALL_VAN],
                 LAST_DAY: FRIDAY}), db=dbc.TEST_DB)
    enough_for = -(-doses // doses_field[form.DOSES_PER_SITE])  # rounded up
    assert len(results[SELECTED_SITES]) == enough_for


@pytest.mark.parametrize('status', [lc.DRAFT, lc.OPTIMIZED])
def test_the_results_are_saved(status):
    """With the settings they came from, and the campaign names them."""
    other, campaign = store(status), store(status)
    results = opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    assert results[SELECTED_SITES]
    assert results[CAMPAIGN_ID] == campaign[campaigns_qry.ID]
    assert results[qry.IS_SCENARIO] is False
    assert results[qry.SETTINGS] == SETTINGS
    optimized = {**campaign, STATUS: lc.OPTIMIZED,
                 DEPLOYMENT_ID: results[qry.ID]}
    assert in_database() == [by_id(other, optimized), by_id(results)]


@pytest.fixture
def close_the_countys_sites():
    """A function that does, until the test ends."""
    def set_active(active):
        dbc.get_collection(
            sites_qry.SITES_COLLECTION, db=dbc.TEST_DB).update_many(
                {sites_qry.COUNTY_FIPS: DEMO_COUNTY},
                {'$set': {sites_qry.ACTIVE: active}})
    yield lambda: set_active(False)
    set_active(True)


def test_optimizing_again(close_the_countys_sites):
    """It uses the sites as they are now, and replaces the older results."""
    campaign = store()
    older = opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    close_the_countys_sites()
    campaign = campaigns_qry.get_campaign(campaign[campaigns_qry.ID],
                                          db=dbc.TEST_DB)
    newer = opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    check(newer, campaign)
    assert newer['metrics'] != older['metrics']
    assert in_database() == [
        by_id({**campaign, DEPLOYMENT_ID: newer[qry.ID]}), by_id(newer)]


def someone_renames(campaign):
    campaigns_qry.update_campaign(campaign, {NAME: 'Theirs'}, db=dbc.TEST_DB)


def someone_changes_the_doses(campaign):
    campaigns_qry.update_campaign(campaign, {AVAILABLE_DOSES: 10},
                                  db=dbc.TEST_DB)


def someone_optimizes(campaign):
    opt.optimize_campaign(campaign, db=dbc.TEST_DB)


def someone_deletes(campaign):
    campaigns_qry.delete_campaign(campaign[campaigns_qry.ID], db=dbc.TEST_DB)


@pytest.mark.parametrize('theirs', [
    someone_renames, someone_changes_the_doses, someone_optimizes,
    someone_deletes])
def test_the_campaign_changes_while_the_optimizer_runs(monkeypatch, theirs):
    """Their change is kept, and these results aren't."""
    campaign = store()
    kept = []

    def run_meanwhile(*args):
        monkeypatch.setattr(opt, 'simulate', simulate)
        theirs(campaign)
        kept.extend(in_database())
        return simulate(*args)
    monkeypatch.setattr(opt, 'simulate', run_meanwhile)
    with pytest.raises(lc.ConflictError):
        opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    assert in_database() == kept


@pytest.mark.parametrize('status', [
    status for status, allowed in lc.STATE_TABLE.items()
    if lc.OPTIMIZE not in allowed])
def test_a_status_that_does_not_allow_it(monkeypatch, status):
    """It's refused without running the optimizer."""
    campaign = store(status)
    monkeypatch.setattr(opt, 'simulate', None)
    with pytest.raises(lc.ConflictError):
        opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    assert in_database() == [by_id(campaign), {}]


@pytest.mark.parametrize('setting', [
    {RADIUS_KM: '5'}, {RADIUS_KM: 0}, {RADIUS_KM: 1e307},
    {AVAILABLE_DOSES: 1.5}, {UNIT_IDS: []}, {UNIT_IDS: [VAN_1, BROKEN_VAN]},
    {UNIT_IDS: [str(ObjectId())]}, {LAST_DAY: None}, {FIRST_DAY: FRIDAY},
    {COUNTY_FIPS: NOT_A_COUNTY}], ids=str)
def test_a_setting_it_cannot_use(setting):
    """
    The API never stores one, but someone could by hand, and a unit can have
    broken down, or a county's areas be gone, since it was stored.
    """
    campaign = store(**setting)
    with pytest.raises(ValueError):
        opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    assert in_database() == [by_id(campaign), {}]


@pytest.mark.parametrize('changes', [
    {}, {RADIUS_KM: 5}, {RADIUS_KM: 10}, {AVAILABLE_DOSES: 400},
    {UNIT_IDS: [VAN_2]}, {LAST_DAY: MONDAY}, {FIRST_DAY: TUESDAY},
    {UNIT_IDS: [VAN_3, WEEKEND_VAN], FIRST_DAY: FRIDAY,
     LAST_DAY: NEXT_SUNDAY, RADIUS_KM: 2.5, AVAILABLE_DOSES: 600}], ids=str)
def test_a_scenario_is_right(changes):
    """
    As if the campaign had those settings. A bigger radius than its own 1 km
    has more vaccination sites in range.
    """
    campaign = store(**{RADIUS_KM: 1})
    scenario = opt.simulate_campaign(campaign, changes, db=dbc.TEST_DB)
    check(scenario, {**campaign, **changes})


def test_sites_that_cannot_be_used():
    """Others are chosen instead. Each is saved once, even if sent twice."""
    campaign = store()
    results = opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    best = [pick[SITE_ID] for pick in results[SELECTED_SITES]][:3]
    scenario = opt.simulate_campaign(
        campaign, {UNAVAILABLE_SITE_IDS: best + best}, db=dbc.TEST_DB)
    check(scenario, {**campaign, UNAVAILABLE_SITE_IDS: best})
    assert scenario[SELECTED_SITES]
    assert scenario[qry.SETTINGS] == {**SETTINGS, UNAVAILABLE_SITE_IDS: best}


@pytest.mark.parametrize('status', lc.STATE_TABLE)
def test_a_scenario_is_all_that_is_saved(status):
    """The campaign and its results stay as they are, in any status."""
    campaign = store(status)
    others = in_database()
    scenario = opt.simulate_campaign(campaign, {AVAILABLE_DOSES: 500},
                                     db=dbc.TEST_DB)
    assert scenario[CAMPAIGN_ID] == campaign[campaigns_qry.ID]
    assert scenario[qry.IS_SCENARIO] is True
    assert scenario[qry.SETTINGS] == {**SETTINGS, AVAILABLE_DOSES: 500}
    assert in_database() == [others[0], {**others[1], **by_id(scenario)}]


def test_the_oldest_scenario_makes_room():
    """The current results always stay."""
    campaign = store()
    results = opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    scenarios = [opt.simulate_campaign(campaign, {}, db=dbc.TEST_DB)
                 for _ in range(qry.MAX_SCENARIOS + 2)]
    _, deployments = in_database()
    assert deployments == by_id(results, *scenarios[-qry.MAX_SCENARIOS:])


@pytest.fixture
def add_site():
    """
    A function that stores someone's own site, of either kind, right at an
    area of the demo county. They are dropped afterwards.
    """
    collections = (sites_qry.SITES_COLLECTION,
                   candidates_qry.CANDIDATES_COLLECTION)

    def add(collection, owner, area):
        like = dbc.read_one(collection, {COUNTY_FIPS: DEMO_COUNTY},
                            db=dbc.TEST_DB)
        del like[dbc.MONGO_ID]
        dbc.create(collection, {**like, dbc.LOCATION: area[dbc.LOCATION],
                                OWNER: owner}, db=dbc.TEST_DB)
    yield add
    for collection in collections:
        dbc.delete_many(collection, {OWNER: {'$ne': None}}, db=dbc.TEST_DB)


@pytest.fixture
def two_campaigns(store_unit):
    """The same campaign for me and for someone else, each with three vans."""
    return [store(**{OWNER: owner, UNIT_IDS: [
        store_unit(**{OWNER: owner}) for _ in range(3)]})
        for owner in (ME, SOMEONE_ELSE)]


@pytest.mark.parametrize('collection', [
    sites_qry.SITES_COLLECTION, candidates_qry.CANDIDATES_COLLECTION])
def test_own_sites_count_only_for_their_owner(two_campaigns, add_site,
                                              collection):
    """
    My sites, on every spot where they could be, change my plan for the
    better. Someone else with the same campaign gets the same plan as before,
    also right after me.
    """
    def plans():
        results = [opt.simulate_campaign(campaign, {}, db=dbc.TEST_DB)
                   for campaign in two_campaigns]
        for result, campaign in zip(results, two_campaigns):
            check(result, campaign)
        return [(result[SELECTED_SITES], result['metrics'])
                for result in results]
    mine, theirs = plans()
    assert mine == theirs
    for area in areas_qry.get_areas(DEMO_COUNTY, db=dbc.TEST_DB):
        add_site(collection, ME, area)
    mine_now, theirs_now = plans()
    assert theirs_now == theirs
    assert (mine_now[1]['post_coverage_pct'] > mine[1]['post_coverage_pct'])


@pytest.mark.parametrize('run', [
    lambda campaign, unit_ids: opt.optimize_campaign(
        {**campaign, UNIT_IDS: unit_ids}, db=dbc.TEST_DB),
    lambda campaign, unit_ids: opt.simulate_campaign(
        campaign, {UNIT_IDS: unit_ids}, db=dbc.TEST_DB)],
    ids=['optimize', 'simulate'])
def test_someone_elses_unit(two_campaigns, run):
    """It's refused like one that isn't stored."""
    mine, theirs = two_campaigns
    before = in_database()
    for unit_id in (theirs[UNIT_IDS][0], VAN_1, str(ObjectId())):
        with pytest.raises(ValueError) as error:
            run(mine, [mine[UNIT_IDS][0], unit_id])
        assert str(error.value) == (f'{UNIT_IDS} {campaigns_qry.CANNOT_GO}: '
                                    f'{[unit_id]}')
    assert in_database() == before


def test_someone_elses_site_cannot_be_left_out(two_campaigns, add_site):
    """It couldn't be chosen anyway, so it's refused like an unknown one."""
    mine, theirs = two_campaigns
    area = areas_qry.get_areas(DEMO_COUNTY, db=dbc.TEST_DB)[0]
    add_site(candidates_qry.CANDIDATES_COLLECTION, SOMEONE_ELSE, area)
    site_id = candidates_qry.get_sites(
        owner=SOMEONE_ELSE, db=dbc.TEST_DB)[-1][candidates_qry.ID]
    changes = {UNAVAILABLE_SITE_IDS: [site_id]}
    assert opt.simulate_campaign(theirs, changes, db=dbc.TEST_DB)
    with pytest.raises(ValueError, match=opt.NOT_CANDIDATES):
        opt.simulate_campaign(mine, changes, db=dbc.TEST_DB)


@pytest.mark.parametrize('changes', [
    {'max_sites': 1}, {'mobile_units': 1}, {COUNTY_FIPS: OTHER_COUNTY},
    {NAME: 'Another name'}, {STATUS: lc.DRAFT}, {RADIUS_KM: 0},
    {RADIUS_KM: '5'}, {UNIT_IDS: None}, {UNIT_IDS: []},
    {UNIT_IDS: [VAN_1, VAN_1]}, {UNIT_IDS: [BROKEN_VAN]},
    {FIRST_DAY: '20270111'}, {LAST_DAY: '2027-01-10'},
    {AVAILABLE_DOSES: None}, {AVAILABLE_DOSES: 2 ** 63},
    *({UNAVAILABLE_SITE_IDS: site_ids} for site_ids in (
        None, 5, 'text', {}, [None], [5], [[]], [{}], ['not an id']))],
    ids=str)
def test_a_change_it_cannot_make(changes):
    """None of them is ignored."""
    campaign = store()
    with pytest.raises(ValueError):
        opt.simulate_campaign(campaign, changes, db=dbc.TEST_DB)
    assert in_database() == [by_id(campaign), {}]


def test_a_site_in_another_county():
    """It couldn't be chosen anyway, so it must be a mistake."""
    campaign = store()
    site = candidates_qry.get_sites(OTHER_COUNTY, db=dbc.TEST_DB)[0]
    with pytest.raises(ValueError):
        opt.simulate_campaign(
            campaign, {UNAVAILABLE_SITE_IDS: [site[candidates_qry.ID]]},
            db=dbc.TEST_DB)
    assert in_database() == [by_id(campaign), {}]


def test_the_campaign_is_deleted_while_a_scenario_runs(monkeypatch):
    """The scenario goes with it."""
    campaign = store()

    def run_meanwhile(*args):
        someone_deletes(campaign)
        return simulate(*args)
    monkeypatch.setattr(opt, 'simulate', run_meanwhile)
    with pytest.raises(lc.ConflictError):
        opt.simulate_campaign(campaign, {}, db=dbc.TEST_DB)
    assert in_database() == [{}, {}]
