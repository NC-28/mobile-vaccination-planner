"""
Tests for optimizing stored campaigns, on the real areas and sites. The
right answer is worked out separately, from MongoDB's own distances.
"""
import pytest
from bson import ObjectId

import areas.query as areas_qry
import campaigns.lifecycle as lc
import campaigns.query as campaigns_qry
import candidate_sites.query as candidates_qry
import data.db_connect as dbc
import deployments.optimize as opt
import deployments.query as qry
import vaccination_sites.query as sites_qry
from access.optimizer import (CAMPAIGN_ID, SELECTED_SITES, SITE_ID,
                              optimize)
from campaigns.query import (AVAILABLE_DOSES, COUNTY_FIPS, DEPLOYMENT_ID,
                             MAX_SITES, MOBILE_UNITS, NAME, OBJECTIVE,
                             RADIUS_KM, STATUS)

DEMO_COUNTY, OTHER_COUNTY = '36007', '36001'
NOT_A_COUNTY = '00000'
NEW = {
    NAME: 'Broome flu clinics',
    COUNTY_FIPS: DEMO_COUNTY,
    AVAILABLE_DOSES: 1500,
    MOBILE_UNITS: 3,
    MAX_SITES: 6,
    RADIUS_KM: 5,
    OBJECTIVE: campaigns_qry.MAX_COVERAGE,
}

pytestmark = pytest.mark.usefixtures('no_campaigns')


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


def check(result, campaign):
    """
    Work the results out again, and check that each chosen site reached the
    most people still without access, and that it didn't stop too soon.
    """
    def within(collection, doc):
        return dbc.read_within(collection, doc[dbc.LOCATION],
                               campaign[RADIUS_KM], db=dbc.TEST_DB)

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
               if any(site[sites_qry.ACTIVE]
                      for site in within(sites_qry.SITES_COLLECTION, area))}
    reach, stored = {}, {}
    for site in dbc.read(candidates_qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB,
                         no_id=False, filt=in_county):
        nearby = within(areas_qry.AREAS_COLLECTION, site)
        reach[site[dbc.MONGO_ID]] = set(people) & {
            area[areas_qry.GEOID] for area in nearby}
        stored[site[dbc.MONGO_ID]] = site

    before, doses_left = count(covered), campaign[AVAILABLE_DOSES]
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
    limit = campaign[MAX_SITES] if campaign[MOBILE_UNITS] else 0
    assert len(picks) <= limit
    assert len(picks) == limit or not doses_left or not most_left()
    assert result['metrics'] == {
        'baseline_coverage_pct': round(100 * before / count(people), 2),
        'post_coverage_pct': round(100 * count(covered) / count(people), 2),
        'additional_population': count(covered) - before,
        'doses_allocated': campaign[AVAILABLE_DOSES] - doses_left,
        'doses_unused': doses_left,
        'sites_selected': len(picks),
    }


@pytest.mark.parametrize('changes', [
    {}, {RADIUS_KM: 1}, {RADIUS_KM: 2.5}, {RADIUS_KM: 10},
    {MAX_SITES: 2}, {MAX_SITES: 0}, {AVAILABLE_DOSES: 400},
    {AVAILABLE_DOSES: 0}, {MOBILE_UNITS: 0}, {COUNTY_FIPS: OTHER_COUNTY},
], ids=str)
def test_the_results_are_right(changes):
    campaign = store(**changes)
    check(opt.optimize_campaign(campaign, db=dbc.TEST_DB), campaign)


@pytest.mark.parametrize('status', [lc.DRAFT, lc.OPTIMIZED])
def test_the_results_are_saved(status):
    """With the settings they came from, and the campaign names them."""
    other, campaign = store(status), store(status)
    results = opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    assert results[SELECTED_SITES]
    assert results[CAMPAIGN_ID] == campaign[campaigns_qry.ID]
    assert results[qry.IS_SCENARIO] is False
    assert results[qry.SETTINGS] == {
        field: NEW[field] for field in campaigns_qry.SETTINGS}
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
    """It uses the sites as they are now. The older results are kept."""
    campaign = store()
    older = opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    close_the_countys_sites()
    campaign = campaigns_qry.get_campaign(campaign[campaigns_qry.ID],
                                          db=dbc.TEST_DB)
    newer = opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    check(newer, campaign)
    assert newer['metrics'] != older['metrics']
    assert in_database() == [
        by_id({**campaign, DEPLOYMENT_ID: newer[qry.ID]}),
        by_id(older, newer)]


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
        monkeypatch.setattr(opt, 'optimize', optimize)
        theirs(campaign)
        kept.extend(in_database())
        return optimize(*args)
    monkeypatch.setattr(opt, 'optimize', run_meanwhile)
    with pytest.raises(lc.ConflictError):
        opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    assert in_database() == kept


@pytest.mark.parametrize('status', [
    status for status, allowed in lc.STATE_TABLE.items()
    if lc.OPTIMIZE not in allowed])
def test_a_status_that_does_not_allow_it(monkeypatch, status):
    """It's refused without running the optimizer."""
    campaign = store(status)
    monkeypatch.setattr(opt, 'optimize', None)
    with pytest.raises(lc.ConflictError):
        opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    assert in_database() == [by_id(campaign), {}]


@pytest.mark.parametrize('setting', [
    {RADIUS_KM: '5'}, {RADIUS_KM: 0}, {RADIUS_KM: 1e307}, {MAX_SITES: -1},
    {AVAILABLE_DOSES: 1.5}, {MOBILE_UNITS: None},
    {COUNTY_FIPS: NOT_A_COUNTY}], ids=str)
def test_a_setting_it_cannot_use(setting):
    """
    The API never stores one, but someone could by hand, and a county's
    areas can be gone since it was stored.
    """
    campaign = store(**setting)
    with pytest.raises(ValueError):
        opt.optimize_campaign(campaign, db=dbc.TEST_DB)
    assert in_database() == [by_id(campaign), {}]
