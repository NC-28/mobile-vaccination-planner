"""
Tests for the route of a deployment, on the real areas and sites. routing/
tests the rules; these check that it uses the units and opening hours as they
are now, and compare its distances with MongoDB's.
"""
import pytest
from bson import ObjectId

import areas.load as areas_load
import campaigns.lifecycle as lc
import campaigns.query as campaigns_qry
import candidate_sites.load as candidates_load
import candidate_sites.query as candidates_qry
import data.db_connect as dbc
import deployments.query as qry
import deployments.route as route
import mobile_units.query as units_qry
from access.optimizer import DOSES, SELECTED_SITES, SITE_ID
from data.checks import DAYS, END, START, WEEK
from deployments.optimize import optimize_campaign, simulate_campaign
from geo.distance import km_to_meters
from geo.points import make_point
from mobile_units.query import (ACTIVE, BASE_LOCATION, DOSE_CAPACITY,
                                OPERATING_WINDOW)
from routing.schedule import VISIT_DATE
from routing.unit_assignment import (CLOSED, NO_DAYS, NO_UNITS,
                                     TOO_FEW_DOSES)
from security.security import OWNER

BINGHAMTON, DEPOSIT = make_point(42.0965, -75.9121), make_point(42.06, -75.43)
WEEKDAYS = {DAYS: list(WEEK[:5]), START: '09:00', END: '17:00'}
WEDNESDAY = {DAYS: ['Wed'], START: '10:00', END: '20:00'}
SUNDAY = {DAYS: ['Sun'], START: '10:00', END: '15:00'}
MONDAY, TUESDAY, THAT_WEDNESDAY, FRIDAY = (
    '2027-01-11', '2027-01-12', '2027-01-13', '2027-01-15')
CAMPAIGN = {
    campaigns_qry.NAME: 'Broome flu clinics',
    campaigns_qry.COUNTY_FIPS: '36007',
    campaigns_qry.AVAILABLE_DOSES: 1500,
    campaigns_qry.FIRST_DAY: MONDAY,
    campaigns_qry.LAST_DAY: TUESDAY,
    campaigns_qry.RADIUS_KM: 5,
    campaigns_qry.OBJECTIVE: campaigns_qry.MAX_COVERAGE,
}


@pytest.fixture
def unit_ids(store_unit):
    """Three units, each enough for two of the campaign's six sites."""
    return [store_unit() for _ in range(3)]


@pytest.fixture
def campaign(no_campaigns, unit_ids):
    doc = {**CAMPAIGN, campaigns_qry.UNIT_IDS: unit_ids,
           campaigns_qry.STATUS: lc.DRAFT, campaigns_qry.DEPLOYMENT_ID: None}
    campaign_id = dbc.create(campaigns_qry.CAMPAIGNS_COLLECTION, dict(doc),
                             db=dbc.TEST_DB).inserted_id
    return {**doc, campaigns_qry.ID: str(campaign_id)}


@pytest.fixture
def results(campaign):
    return optimize_campaign(campaign, db=dbc.TEST_DB)


def change_unit(unit_id, changes):
    dbc.update(units_qry.UNITS_COLLECTION, dbc.id_filter(unit_id), changes,
               db=dbc.TEST_DB)


def plan(deployment):
    """The route of a deployment, as it would be read."""
    stored = qry.get_deployment(deployment[qry.ID], db=dbc.TEST_DB)
    planned = route.plan_route(stored, db=dbc.TEST_DB)
    assert planned[route.DEPLOYMENT_ID] == deployment[qry.ID]
    assert stored == qry.get_deployment(deployment[qry.ID], db=dbc.TEST_DB)
    return planned


def visits(planned):
    """Each site's unit and date, by the site's id."""
    return {visit[SITE_ID]: (unit_route[route.UNIT][units_qry.ID],
                             visit[VISIT_DATE])
            for unit_route in planned[route.ROUTES]
            for visit in unit_route[route.VISITS]}


def ids(sites):
    return [site[SITE_ID] for site in sites]


@pytest.fixture
def set_hours():
    """A function that gives a site opening hours, until the test ends."""
    changed = set()

    def give(site_id, hours):
        changed.add(site_id)
        dbc.update(candidates_qry.CANDIDATES_COLLECTION,
                   dbc.id_filter(site_id),
                   {candidates_qry.AVAILABILITY: hours}, db=dbc.TEST_DB)
    yield give
    for site_id in list(changed):
        give(site_id, None)


def mongo_km(start, site_id):
    """MongoDB's own distance from a point to a candidate site."""
    rows = dbc.get_collection(
        candidates_qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB).aggregate([
            {'$geoNear': {'near': start, 'distanceField': 'meters',
                          'spherical': True, 'key': dbc.LOCATION,
                          'query': {dbc.MONGO_ID: ObjectId(site_id)}}}])
    return next(rows)['meters'] / km_to_meters(1)


def test_every_site_is_visited(results, unit_ids):
    """
    Once, with what the results say about it. Each unit always goes to the
    nearest site it has left, one a day, and the sums add up.
    """
    planned = plan(results)
    sites = {site[SITE_ID]: site for site in results[SELECTED_SITES]}
    assert sites
    assert planned[route.UNASSIGNED] == []
    stored = {unit[units_qry.ID]: unit
              for unit in units_qry.get_units(db=dbc.TEST_DB)}
    assert [unit_route[route.UNIT] for unit_route in planned[route.ROUTES]
            ] == [stored[unit_id] for unit_id in unit_ids]
    seen = []
    for unit_route in planned[route.ROUTES]:
        here, total_km = BINGHAMTON, 0
        left = ids(unit_route[route.VISITS])
        for day, visit in zip((MONDAY, TUESDAY), unit_route[route.VISITS],
                              strict=True):
            site = sites[visit[SITE_ID]]
            km = min(mongo_km(here, site_id) for site_id in left)
            left.remove(visit[SITE_ID])
            assert visit == {**site, VISIT_DATE: day,
                             START: WEEKDAYS[START], END: WEEKDAYS[END],
                             route.DISTANCE_KM: pytest.approx(km, abs=.001)}
            seen.append(visit[SITE_ID])
            here, total_km = site[dbc.LOCATION], total_km + km
        assert unit_route[route.DISTANCE_KM] == pytest.approx(
            total_km, abs=.001)
        assert unit_route[DOSES] == sum(
            visit[DOSES] for visit in unit_route[route.VISITS])
    assert sorted(seen) == sorted(sites)


def going(planned):
    """The ids of the units that a route sends out."""
    return [unit_route[route.UNIT][units_qry.ID]
            for unit_route in planned[route.ROUTES]]


def test_a_scenario_with_fewer_units(campaign, results, unit_ids):
    """
    Only its own go, in its order, and it has only as many sites as they can
    visit. The results still send all three.
    """
    last_two = [unit_ids[2], unit_ids[1]]
    scenario = simulate_campaign(
        campaign, {campaigns_qry.UNIT_IDS: last_two}, db=dbc.TEST_DB)
    planned = plan(scenario)
    assert going(planned) == last_two
    assert sorted(visits(planned)) == sorted(ids(scenario[SELECTED_SITES]))
    assert planned[route.UNASSIGNED] == []
    assert len(scenario[SELECTED_SITES]) < len(results[SELECTED_SITES])
    assert going(plan(results)) == unit_ids


def test_a_unit_that_is_not_in_the_campaign(results, unit_ids, store_unit):
    """It stays home, although it carries more than the others."""
    before = plan(results)
    store_unit(**{DOSE_CAPACITY: 2000})
    assert plan(results) == before
    assert going(before) == unit_ids


def test_only_the_owners_units_go(results, unit_ids):
    """The units are the owner's, so nobody else's route sends them out."""
    before = going(plan(results))
    for unit_id in unit_ids:
        change_unit(unit_id, {OWNER: 'planner'})
    stored = qry.get_deployment(results[qry.ID], db=dbc.TEST_DB)
    assert before == going(route.plan_route(stored, 'planner',
                                            db=dbc.TEST_DB))
    for owner in ('plan', None):
        assert going(route.plan_route(stored, owner, db=dbc.TEST_DB)) == []


@pytest.mark.parametrize('changes', [
    {ACTIVE: False}, {BASE_LOCATION: DEPOSIT}, {OPERATING_WINDOW: SUNDAY}],
    ids=lambda changes: next(iter(changes)))
def test_a_unit_that_changes(results, unit_ids, changes):
    """It shows at once. A breakdown leaves its sites to the others."""
    unit_id, *others = unit_ids
    before = plan(results)
    change_unit(unit_id, changes)
    after = plan(results)
    assert after != before
    units = {unit_route[route.UNIT][units_qry.ID]: unit_route
             for unit_route in after[route.ROUTES]}
    if changes == {ACTIVE: False}:
        assert going(after) == others
    else:
        assert units[unit_id][route.UNIT].items() >= changes.items()


def test_a_deleted_unit(results, unit_ids):
    """The others take what they can, and the rest say why they can't."""
    unit_id, *others = unit_ids
    units_qry.delete_unit(unit_id, db=dbc.TEST_DB)
    planned = plan(results)
    assert going(planned) == others
    visited = visits(planned)
    left_out = [site for site in results[SELECTED_SITES]
                if site[SITE_ID] not in visited]
    assert left_out  # two units carry 1,000 of the 1,500 doses
    assert planned[route.UNASSIGNED] == [
        {**site, route.REASON: TOO_FEW_DOSES} for site in left_out]


def test_the_hours_of_a_site(campaign, results, set_hours):
    """
    As they are now, not when the campaign was optimized. One that opens on
    Wednesdays gets no visit until Tuesday, but does if there's more time.
    """
    longer = simulate_campaign(campaign, {campaigns_qry.LAST_DAY: FRIDAY},
                               db=dbc.TEST_DB)
    first, second, *_ = ids(results[SELECTED_SITES])
    set_hours(first, WEDNESDAY)
    set_hours(second, SUNDAY)
    planned = plan(results)
    assert ids(planned[route.UNASSIGNED]) == [first, second]
    assert {site[route.REASON] for site in planned[route.UNASSIGNED]
            } == {CLOSED}
    planned = plan(longer)
    visited = {visit[SITE_ID]: visit for unit_route in planned[route.ROUTES]
               for visit in unit_route[route.VISITS]}
    assert visited[first][VISIT_DATE] == THAT_WEDNESDAY
    assert visited[first][START] == WEDNESDAY[START]
    assert visited[first][END] == WEEKDAYS[END]
    assert ids(planned[route.UNASSIGNED]) == [second]
    assert planned[route.UNASSIGNED][0][route.REASON] == CLOSED
    set_hours(first, None)
    set_hours(second, None)
    assert plan(results)[route.UNASSIGNED] == []


def test_a_unit_that_works_fewer_days_now(results, unit_ids):
    """The others have no days left either, although they have the doses."""
    for unit_id in unit_ids:
        change_unit(unit_id, {DOSE_CAPACITY: 2000})
    change_unit(unit_ids[0], {OPERATING_WINDOW: {**WEEKDAYS, DAYS: ['Tue']}})
    planned = plan(results)
    assert [len(unit_route[route.VISITS])
            for unit_route in planned[route.ROUTES]] == [1, 2, 2]
    left_out, = planned[route.UNASSIGNED]
    assert left_out[route.REASON] == NO_DAYS


def test_sites_that_are_gone(results):
    """
    Deleting one doesn't change the route, and neither does losing them all
    and loading them with new ids: the results say where they are.
    """
    before = plan(results)
    gone = results[SELECTED_SITES][0][SITE_ID]
    assert candidates_qry.delete_site(gone, db=dbc.TEST_DB)
    assert plan(results) == before
    dbc.drop(candidates_qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)
    candidates_load.load_candidates(db=dbc.TEST_DB,
                                    codes=areas_load.TEST_STATES)
    assert not any(candidates_qry.get_site(site_id, db=dbc.TEST_DB)
                   for site_id in ids(results[SELECTED_SITES]))
    assert plan(results) == before


def test_no_active_units(results, unit_ids):
    """Every site is listed, in the order it was chosen."""
    for unit_id in unit_ids:
        change_unit(unit_id, {ACTIVE: False})
    assert plan(results) == {
        route.DEPLOYMENT_ID: results[qry.ID], route.ROUTES: [],
        route.UNASSIGNED: [{**site, route.REASON: NO_UNITS}
                           for site in results[SELECTED_SITES]]}


def test_no_sites_chosen(campaign):
    """The units have nothing to do."""
    scenario = simulate_campaign(
        campaign, {campaigns_qry.AVAILABLE_DOSES: 0}, db=dbc.TEST_DB)
    units = units_qry.get_units(db=dbc.TEST_DB)
    assert plan(scenario) == {
        route.DEPLOYMENT_ID: scenario[qry.ID], route.UNASSIGNED: [],
        route.ROUTES: [{route.UNIT: unit, DOSES: 0, route.DISTANCE_KM: 0,
                        route.VISITS: []} for unit in units]}
