"""
Tests for the route of a deployment, on the real areas and sites. routing/
tests the rules; these check that it uses the units and opening hours as they
are now, and compare its distances with MongoDB's.
"""
import pytest
from bson import ObjectId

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
from routing.schedule import VISIT_DAY, VISIT_WEEK
from routing.unit_assignment import CLOSED, NO_UNITS, TOO_FEW_DOSES

BINGHAMTON, DEPOSIT = make_point(42.0965, -75.9121), make_point(42.06, -75.43)
WEEKDAYS = {DAYS: list(WEEK[:5]), START: '09:00', END: '17:00'}
WEDNESDAY = {DAYS: ['Wed'], START: '10:00', END: '20:00'}
SUNDAY = {DAYS: ['Sun'], START: '10:00', END: '15:00'}
CAMPAIGN = {
    campaigns_qry.NAME: 'Broome flu clinics',
    campaigns_qry.COUNTY_FIPS: '36007',
    campaigns_qry.AVAILABLE_DOSES: 1500,
    campaigns_qry.MOBILE_UNITS: 3,
    campaigns_qry.MAX_SITES: 6,
    campaigns_qry.RADIUS_KM: 5,
    campaigns_qry.OBJECTIVE: campaigns_qry.MAX_COVERAGE,
}

pytestmark = pytest.mark.usefixtures('no_campaigns', 'no_units')


@pytest.fixture
def no_units():
    """Start with no mobile units, and drop any the test stores."""
    dbc.drop(units_qry.UNITS_COLLECTION, db=dbc.TEST_DB)
    yield
    dbc.drop(units_qry.UNITS_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture
def campaign(no_campaigns):
    doc = {**CAMPAIGN, campaigns_qry.STATUS: lc.DRAFT,
           campaigns_qry.DEPLOYMENT_ID: None}
    campaign_id = dbc.create(campaigns_qry.CAMPAIGNS_COLLECTION, dict(doc),
                             db=dbc.TEST_DB).inserted_id
    return {**doc, campaigns_qry.ID: str(campaign_id)}


@pytest.fixture
def results(campaign):
    return optimize_campaign(campaign, db=dbc.TEST_DB)


def store_units(count, **changes):
    """Store units directly. Return their ids."""
    return [str(dbc.create(units_qry.UNITS_COLLECTION, {
        units_qry.NAME: f'Van {number}', DOSE_CAPACITY: 500, ACTIVE: True,
        OPERATING_WINDOW: WEEKDAYS, BASE_LOCATION: BINGHAMTON, **changes},
        db=dbc.TEST_DB).inserted_id) for number in range(1, count + 1)]


def plan(deployment):
    """The route of a deployment, as it would be read."""
    stored = qry.get_deployment(deployment[qry.ID], db=dbc.TEST_DB)
    planned = route.plan_route(stored, db=dbc.TEST_DB)
    assert planned[route.DEPLOYMENT_ID] == deployment[qry.ID]
    assert stored == qry.get_deployment(deployment[qry.ID], db=dbc.TEST_DB)
    return planned


def visits(planned):
    """Each site's unit, week and day, by the site's id."""
    return {visit[SITE_ID]: (unit_route[route.UNIT][units_qry.ID],
                             visit[VISIT_WEEK], visit[VISIT_DAY])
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


def test_every_site_is_visited(results):
    """
    Once, with what the results say about it. Each unit always goes to the
    nearest site it has left, and the sums add up.
    """
    unit_ids = store_units(3)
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
        for visit in unit_route[route.VISITS]:
            site = sites[visit[SITE_ID]]
            km = min(mongo_km(here, site_id) for site_id in left)
            left.remove(visit[SITE_ID])
            assert visit == {**site, VISIT_WEEK: 1,
                             VISIT_DAY: visit[VISIT_DAY],
                             START: WEEKDAYS[START], END: WEEKDAYS[END],
                             route.DISTANCE_KM: pytest.approx(km, abs=.001)}
            seen.append(visit[SITE_ID])
            here, total_km = site[dbc.LOCATION], total_km + km
        assert unit_route[route.DISTANCE_KM] == pytest.approx(
            total_km, abs=.001)
        assert unit_route[DOSES] == sum(
            visit[DOSES] for visit in unit_route[route.VISITS])
    assert sorted(seen) == sorted(sites)


def test_a_scenario_with_fewer_units(campaign, results):
    """It uses as many as its own settings say. The results still use 3."""
    store_units(3)
    scenario = simulate_campaign(campaign, {campaigns_qry.MOBILE_UNITS: 2},
                                 db=dbc.TEST_DB)
    planned = plan(scenario)
    assert len(planned[route.ROUTES]) == 2
    visited = visits(planned)
    left_out = [site for site in scenario[SELECTED_SITES]
                if site[SITE_ID] not in visited]
    assert left_out  # two units carry 1,000 of the 1,500 doses
    assert planned[route.UNASSIGNED] == [
        {**site, route.REASON: TOO_FEW_DOSES} for site in left_out]
    assert len(plan(results)[route.ROUTES]) == 3


@pytest.mark.parametrize('changes', [
    {ACTIVE: False}, {BASE_LOCATION: DEPOSIT}, {OPERATING_WINDOW: SUNDAY}],
    ids=lambda changes: next(iter(changes)))
def test_a_unit_that_changes(results, changes):
    """It shows at once. A breakdown leaves its sites to the others."""
    unit_id, *others = store_units(3)
    before = plan(results)
    dbc.update(units_qry.UNITS_COLLECTION, dbc.id_filter(unit_id), changes,
               db=dbc.TEST_DB)
    after = plan(results)
    assert after != before
    units = {unit_route[route.UNIT][units_qry.ID]: unit_route
             for unit_route in after[route.ROUTES]}
    if changes == {ACTIVE: False}:
        assert sorted(units) == sorted(others)
    else:
        assert units[unit_id][route.UNIT].items() >= changes.items()


def test_a_deleted_unit(results):
    unit_id, other = store_units(2, **{DOSE_CAPACITY: 2000})
    units_qry.delete_unit(unit_id, db=dbc.TEST_DB)
    planned = plan(results)
    assert {unit for unit, _, _ in visits(planned).values()} == {other}
    assert planned[route.UNASSIGNED] == []


def test_the_hours_of_a_site(results, set_hours):
    """As they are now, not when the campaign was optimized."""
    store_units(3)
    first, second, *_ = ids(results[SELECTED_SITES])
    set_hours(first, WEDNESDAY)
    set_hours(second, SUNDAY)
    planned = plan(results)
    visited = {visit[SITE_ID]: visit for unit_route in planned[route.ROUTES]
               for visit in unit_route[route.VISITS]}
    assert visited[first][VISIT_DAY] == 'Wed'
    assert visited[first][START] == WEDNESDAY[START]
    assert visited[first][END] == WEEKDAYS[END]
    assert ids(planned[route.UNASSIGNED]) == [second]
    assert planned[route.UNASSIGNED][0][route.REASON] == CLOSED
    set_hours(first, None)
    set_hours(second, None)
    assert plan(results)[route.UNASSIGNED] == []


def test_sites_that_are_gone(results):
    """
    Deleting one doesn't change the route, and neither does loading them all
    again with new ids: the results say where they are.
    """
    store_units(3)
    before = plan(results)
    gone = results[SELECTED_SITES][0][SITE_ID]
    assert candidates_qry.delete_site(gone, db=dbc.TEST_DB)
    assert plan(results) == before
    candidates_load.load_candidates(db=dbc.TEST_DB)
    assert not any(candidates_qry.get_site(site_id, db=dbc.TEST_DB)
                   for site_id in ids(results[SELECTED_SITES]))
    assert plan(results) == before


def test_no_active_units(results):
    """Every site is listed, in the order it was chosen."""
    store_units(2, **{ACTIVE: False})
    assert plan(results) == {
        route.DEPLOYMENT_ID: results[qry.ID], route.ROUTES: [],
        route.UNASSIGNED: [{**site, route.REASON: NO_UNITS}
                           for site in results[SELECTED_SITES]]}


def test_no_sites_chosen(campaign):
    """The units have nothing to do."""
    store_units(1)
    scenario = simulate_campaign(campaign, {campaigns_qry.MAX_SITES: 0},
                                 db=dbc.TEST_DB)
    unit, = units_qry.get_units(db=dbc.TEST_DB)
    assert plan(scenario) == {
        route.DEPLOYMENT_ID: scenario[qry.ID], route.UNASSIGNED: [],
        route.ROUTES: [{route.UNIT: unit, DOSES: 0, route.DISTANCE_KM: 0,
                        route.VISITS: []}]}
