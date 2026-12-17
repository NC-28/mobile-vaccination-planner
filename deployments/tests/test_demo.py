"""
Tests for saving the sample and giving it to another account, on campaigns
optimized with the real areas and sites.
"""
import json

import pytest

import campaigns.query as campaigns_qry
import candidate_sites.query as candidates_qry
import data.db_connect as dbc
import deployments.demo as demo
import deployments.query as qry
import deployments.route as route
import mobile_units.query as units_qry
import security.accounts as accounts
from access.optimizer import SELECTED_SITES, SITE_ID, UNAVAILABLE_SITE_IDS
from deployments.optimize import optimize_campaign, simulate_campaign
from security.security import OWNER

ME, SOMEONE_ELSE, SOMEONE_NEW = 'planner', 'plan', 'visitor'
PASSWORD_HASH = 'the hash of a password'
COLLECTIONS = (units_qry.UNITS_COLLECTION, campaigns_qry.CAMPAIGNS_COLLECTION,
               qry.DEPLOYMENTS_COLLECTION)


def add_account(username):
    dbc.create(accounts.ACCOUNTS_COLLECTION,
               {dbc.MONGO_ID: username, accounts.PASSWORD_HASH: PASSWORD_HASH},
               db=dbc.TEST_DB)


def add_campaign(owner, name, unit_ids):
    campaign_id = campaigns_qry.add_campaign({
        campaigns_qry.NAME: name, campaigns_qry.COUNTY_FIPS: '36007',
        campaigns_qry.AVAILABLE_DOSES: 1000, campaigns_qry.UNIT_IDS: unit_ids,
        campaigns_qry.FIRST_DAY: '2027-01-11',
        campaigns_qry.LAST_DAY: '2027-01-12',
        campaigns_qry.RADIUS_KM: 5}, owner, db=dbc.TEST_DB)
    return campaigns_qry.get_campaign(campaign_id, db=dbc.TEST_DB)


@pytest.fixture
def two_accounts(no_campaigns, store_unit):
    """
    Each has units, a campaign with results and a scenario, and a draft. A
    third account has nothing.
    """
    for username in (ME, SOMEONE_ELSE, SOMEONE_NEW):
        add_account(username)
    for owner in (ME, SOMEONE_ELSE):
        units = [store_unit(**{units_qry.NAME: f'Van {n} of {owner}',
                               OWNER: owner}) for n in range(2)]
        add_campaign(owner, f'Draft of {owner}', units[:1])
        campaign = add_campaign(owner, f'Campaign of {owner}', units)
        optimize_campaign(campaign, db=dbc.TEST_DB)
        simulate_campaign(campaign, {campaigns_qry.AVAILABLE_DOSES: 250},
                          db=dbc.TEST_DB)
    yield
    dbc.drop(accounts.ACCOUNTS_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture
def demo_file(tmp_path):
    return tmp_path / 'bkup' / 'demo.json'


def stored():
    return {collection: dbc.read(collection, db=dbc.TEST_DB, no_id=False)
            for collection in COLLECTIONS}


def everything_of(owner):
    """What an account sees, routes too, without the owner."""
    campaigns = campaigns_qry.get_campaigns(owner, db=dbc.TEST_DB)
    results = [qry.get_deployment(campaign[campaigns_qry.DEPLOYMENT_ID],
                                  db=dbc.TEST_DB) for campaign in campaigns]
    scenarios = [qry.get_scenarios(campaign[campaigns_qry.ID], db=dbc.TEST_DB)
                 for campaign in campaigns]
    routes = [route.plan_route(deployment, owner, db=dbc.TEST_DB)
              for deployment in (*results, *sum(scenarios, [])) if deployment]
    units = units_qry.get_units(owner, db=dbc.TEST_DB)
    assert units and campaigns and any(results) and any(scenarios)
    return json.loads(json.dumps(
        [units, campaigns, results, scenarios, routes]
    ).replace(f'"{OWNER}": "{owner}"', f'"{OWNER}": ""'))


def test_the_sample_is_the_same_in_another_account(two_accounts, demo_file):
    mine = everything_of(ME)
    count = demo.save(ME, demo_file, db=dbc.TEST_DB)
    for collection in COLLECTIONS:
        dbc.drop(collection, db=dbc.TEST_DB)
    assert demo.load(SOMEONE_NEW.upper(), demo_file, db=dbc.TEST_DB) == count
    assert everything_of(SOMEONE_NEW) == mine
    assert count == {name: len(docs) for name, docs in stored().items()}


def test_a_loaded_campaign_can_be_optimized_again(two_accounts, demo_file):
    demo.save(ME, demo_file, db=dbc.TEST_DB)
    for collection in COLLECTIONS:
        dbc.drop(collection, db=dbc.TEST_DB)
    demo.load(SOMEONE_NEW, demo_file, db=dbc.TEST_DB)
    _, campaign = campaigns_qry.get_campaigns(SOMEONE_NEW, db=dbc.TEST_DB)
    before = qry.get_deployment(campaign[campaigns_qry.DEPLOYMENT_ID],
                                db=dbc.TEST_DB)
    after = optimize_campaign(campaign, db=dbc.TEST_DB)
    assert {**after, qry.ID: ''} == {**before, qry.ID: ''}


def test_the_file_has_nothing_about_accounts(two_accounts, demo_file):
    """Of nobody: the repo is public. The names in here aren't the owner."""
    demo.save(ME, demo_file, db=dbc.TEST_DB)
    text = demo_file.read_text(encoding=demo.ENCODING)
    assert f'of {ME}"' in text
    assert f'"{ME}"' not in text
    for other in (OWNER, f'of {SOMEONE_ELSE}"', PASSWORD_HASH,
                  accounts.PASSWORD_HASH):
        assert other not in text


def test_saving_changes_nothing_stored(two_accounts, demo_file):
    before = stored()
    demo.save(ME, demo_file, db=dbc.TEST_DB)
    assert stored() == before


def refused(load, reason):
    """Whether loading is refused for this reason, and stores nothing."""
    before = stored()
    with pytest.raises(ValueError, match=reason):
        load()
    return stored() == before


def test_loading_into_the_wrong_account(two_accounts, demo_file):
    """Also if only one thing of it is there, such as a unit."""
    demo.save(ME, demo_file, db=dbc.TEST_DB)
    for username, reason in ((SOMEONE_NEW, demo.LOADED_ALREADY),
                             ('nobody', demo.NO_ACCOUNT)):
        assert refused(lambda: demo.load(username, demo_file, db=dbc.TEST_DB),
                       reason)
    dbc.drop(campaigns_qry.CAMPAIGNS_COLLECTION, db=dbc.TEST_DB)
    dbc.drop(qry.DEPLOYMENTS_COLLECTION, db=dbc.TEST_DB)
    assert refused(lambda: demo.load(SOMEONE_NEW, demo_file, db=dbc.TEST_DB),
                   demo.LOADED_ALREADY)


def test_loading_again(two_accounts, demo_file):
    """
    It adds what's missing, as after a load that broke off. But what has
    changed since isn't put back.
    """
    demo.save(ME, demo_file, db=dbc.TEST_DB)
    before = stored()
    demo.load(ME, demo_file, db=dbc.TEST_DB)
    assert stored() == before
    draft, _ = campaigns_qry.get_campaigns(ME, db=dbc.TEST_DB)
    found = dbc.id_filter(draft[campaigns_qry.ID])
    dbc.delete(campaigns_qry.CAMPAIGNS_COLLECTION, found, db=dbc.TEST_DB)
    demo.load(ME, demo_file, db=dbc.TEST_DB)
    assert draft in campaigns_qry.get_campaigns(ME, db=dbc.TEST_DB)
    dbc.update(campaigns_qry.CAMPAIGNS_COLLECTION, found,
               {campaigns_qry.NAME: 'Another name'}, db=dbc.TEST_DB)
    assert refused(lambda: demo.load(ME, demo_file, db=dbc.TEST_DB),
                   demo.LOADED_ALREADY)


@pytest.mark.parametrize('limits, limit', [
    (units_qry, 'MAX_UNITS'), (campaigns_qry, 'MAX_CAMPAIGNS')])
def test_an_account_gets_no_more_than_it_can_have(
        two_accounts, demo_file, store_unit, limits, limit):
    demo.save(ME, demo_file, db=dbc.TEST_DB)
    for collection in COLLECTIONS:
        dbc.drop(collection, db=dbc.TEST_DB)
    unit = store_unit(**{OWNER: SOMEONE_NEW})
    for n in range(getattr(limits, limit) - 1):
        if limits is campaigns_qry:
            add_campaign(SOMEONE_NEW, f'Campaign {n}', [unit])
        else:
            store_unit(**{OWNER: SOMEONE_NEW})
    assert refused(lambda: demo.load(SOMEONE_NEW, demo_file, db=dbc.TEST_DB),
                   demo.AT_THE_LIMIT)


@pytest.mark.parametrize('then', [
    lambda site_id: None,
    lambda site_id: candidates_qry.delete_site(site_id, db=dbc.TEST_DB)])
def test_a_plan_with_an_own_site_is_not_saved(two_accounts, demo_file, then):
    """Results have the name and address of each chosen site."""
    _, campaign = campaigns_qry.get_campaigns(ME, db=dbc.TEST_DB)
    results = qry.get_deployment(campaign[campaigns_qry.DEPLOYMENT_ID],
                                 db=dbc.TEST_DB)
    chosen = candidates_qry.get_site(results[SELECTED_SITES][0][SITE_ID],
                                     db=dbc.TEST_DB)
    own = candidates_qry.add_site({
        **{field: chosen[field] for field in candidates_qry.FIELDS},
        candidates_qry.NAME: 'My home'}, ME, db=dbc.TEST_DB)
    # with no other site to choose
    loaded = candidates_qry.get_sites(chosen[candidates_qry.COUNTY_FIPS],
                                      db=dbc.TEST_DB)
    simulate_campaign(campaign, {UNAVAILABLE_SITE_IDS: [
        site[candidates_qry.ID] for site in loaded]}, db=dbc.TEST_DB)
    then(own)
    with pytest.raises(ValueError, match='My home'):
        demo.save(ME, demo_file, db=dbc.TEST_DB)
    candidates_qry.delete_site(own, db=dbc.TEST_DB)
    assert not demo_file.exists()


def test_an_account_without_campaigns_is_not_saved(two_accounts, demo_file):
    """Otherwise it would empty the file."""
    demo.save(ME, demo_file, db=dbc.TEST_DB)
    before = demo_file.read_bytes()
    with pytest.raises(ValueError, match=demo.NO_CAMPAIGNS):
        demo.save(SOMEONE_NEW, demo_file, db=dbc.TEST_DB)
    assert demo_file.read_bytes() == before


def test_the_command(two_accounts, demo_file, monkeypatch, capsys):
    """What `make save_demo` and `make load_demo` run."""
    test_db = dbc.connect_db()[dbc.TEST_DB]
    monkeypatch.setattr(dbc, 'client', {dbc.SE_DB: test_db,
                                        dbc.TEST_DB: test_db})
    for function in (demo.save, demo.load):
        monkeypatch.setattr(function, '__defaults__', (demo_file, dbc.SE_DB))
    with pytest.raises(SystemExit, match='demo.json'):  # none is saved yet
        demo.main([demo.LOAD, ME])
    demo.main([demo.SAVE, ME])
    assert units_qry.UNITS_COLLECTION in capsys.readouterr().out
    with pytest.raises(SystemExit, match=demo.LOADED_ALREADY):
        demo.main([demo.LOAD, SOMEONE_NEW])
    with pytest.raises(SystemExit, match=demo.NO_ACCOUNT):
        demo.main([demo.LOAD, '--', '-dash'])  # a username can start with one
