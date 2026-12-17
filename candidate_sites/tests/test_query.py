from collections import defaultdict
from operator import itemgetter

import pytest
from bson import ObjectId

import access.cache as cache
import areas.load as areas_load
import areas.query as areas_qry
import candidate_sites.query as qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import vaccination_sites.query as sites_qry
from data.checks import MAX_TEXT
from geo.distance import distance_km
from security.security import OWNER

RADIUS_KM = 5  # the default service radius
NOT_AN_ID = 'not an id'
ME, SOMEONE_ELSE = 'planner', 'plan'
NOT_A_SITE_TYPE = 'stadium'
OPEN_HOURS = {'days': ['Mon', 'Wed'], 'start': '09:00', 'end': '17:00'}


def test_candidates_follow_the_contract(loaded_candidates):
    """
    docs/access_contract.md: {id, capacity, location}, for every site in
    the county and no other. They have a name and address too.
    """
    expected = defaultdict(list)
    for site in dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB,
                         no_id=False):
        expected[site[qry.COUNTY_FIPS]].append(
            {qry.ID: site[dbc.MONGO_ID],
             qry.NAME: site[qry.NAME],
             qry.ADDRESS: site[qry.ADDRESS],
             qry.CAPACITY: site[qry.CAPACITY],
             dbc.LOCATION: site[dbc.LOCATION]})
    by_id = itemgetter(qry.ID)
    for county_fips, candidates in expected.items():
        found = qry.get_access_candidates(county_fips, db=dbc.TEST_DB)
        assert sorted(found, key=by_id) == sorted(candidates, key=by_id)


def test_a_county_without_sites_has_no_candidates(loaded_candidates):
    sites = dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)
    county_fips = min({c[dbc.MONGO_ID] for c in counties_load.read_counties()}
                      - {site[qry.COUNTY_FIPS] for site in sites})
    assert qry.get_access_candidates(county_fips, db=dbc.TEST_DB) == []


def test_own_sites_are_only_their_owners_candidates(new_site):
    county = new_site[qry.COUNTY_FIPS]

    def found(owner):
        return {site[qry.ID] for site in qry.get_access_candidates(
            county, owner, db=dbc.TEST_DB)}
    loaded = found(None)
    own = {owner: qry.add_site(new_site, owner, db=dbc.TEST_DB)
           for owner in (ME, SOMEONE_ELSE)}
    for owner, site_id in own.items():
        assert found(owner) == loaded | {site_id}
    assert found(None) == found('nobody yet') == loaded


def test_get_sites_gives_each_site_an_id(loaded_candidates):
    sites = qry.get_sites(db=dbc.TEST_DB)
    ids = [site[qry.ID] for site in sites]
    assert len(sites) == len(dbc.read(qry.CANDIDATES_COLLECTION,
                                      db=dbc.TEST_DB))
    assert all(isinstance(site_id, str) for site_id in ids)
    assert len(set(ids)) == len(ids)
    assert all(dbc.MONGO_ID not in site for site in sites)


def test_get_sites_by_county(loaded_candidates):
    all_sites = qry.get_sites(db=dbc.TEST_DB)
    county = all_sites[0][qry.COUNTY_FIPS]
    sites = qry.get_sites(county, db=dbc.TEST_DB)
    assert sites == [site for site in all_sites
                     if site[qry.COUNTY_FIPS] == county]


def fill_cache():
    cache.put(cache.make_key([], [], RADIUS_KM), [])


@pytest.fixture
def new_site(indexed_counties, indexed_areas, loaded_candidates):
    """
    A copy of a loaded site, to add through add_site. Drops the ones added for
    an owner afterwards.
    """
    yield dbc.read(qry.CANDIDATES_COLLECTION, db=dbc.TEST_DB)[0]
    dbc.delete_many(qry.CANDIDATES_COLLECTION, {OWNER: {'$ne': None}},
                    db=dbc.TEST_DB)


@pytest.fixture
def bad_changes(new_site):
    """Changes that each make new_site invalid."""
    other_state = next(c for c in counties_load.read_counties()
                       if c[counties_qry.STATE_FIPS]
                       != new_site[qry.STATE_FIPS])
    areas = areas_load.read_areas()
    own = [area[dbc.LOCATION] for area in areas
           if area[areas_qry.COUNTY_FIPS] == new_site[qry.COUNTY_FIPS]]
    far = next(area[dbc.LOCATION] for area in areas
               if all(distance_km(area[dbc.LOCATION], point)
                      > counties_qry.MAX_KM_FROM_COUNTY for point in own))
    return [{qry.ID: NOT_AN_ID},
            {OWNER: SOMEONE_ELSE},
            {OWNER: None},
            {dbc.LOCATION: None},
            {qry.CAPACITY: -1},
            {qry.CAPACITY: True},
            {qry.SITE_TYPE: NOT_A_SITE_TYPE},
            {qry.NAME: None},
            {qry.NAME: ' '},
            *({field: 'x' * (MAX_TEXT + 1)}
              for field in sites_qry.TEXT_FIELDS),
            # a MongoDB query that matches the site's own county
            {qry.COUNTY_FIPS: {'$eq': new_site[qry.COUNTY_FIPS]}},
            {qry.COUNTY_FIPS: other_state[dbc.MONGO_ID]},
            {dbc.LOCATION: far},
            {qry.AVAILABILITY: 'weekdays'}]


def test_add_site_then_get_it(new_site):
    fill_cache()
    site_id = qry.add_site(new_site, db=dbc.TEST_DB)
    assert cache.size() == 0
    assert qry.get_site(site_id, db=dbc.TEST_DB) == {**new_site,
                                                     qry.ID: site_id}


@pytest.mark.parametrize('field', [qry.NAME, qry.ADDRESS])
def test_the_longest_text(new_site, field):
    """In a new site, and in a change."""
    longest = {field: 'x' * MAX_TEXT}
    added = qry.add_site({**new_site, **longest}, db=dbc.TEST_DB)
    changed = qry.add_site(new_site, db=dbc.TEST_DB)
    assert qry.update_site(changed, longest, db=dbc.TEST_DB)
    for site_id in (added, changed):
        assert qry.get_site(site_id, db=dbc.TEST_DB) == {
            **new_site, **longest, qry.ID: site_id}


def test_own_sites(new_site):
    """
    Each has its owner, who sees it next to the loaded ones. Nobody else does.
    """
    county = new_site[qry.COUNTY_FIPS]
    loaded = {place: qry.get_sites(place, db=dbc.TEST_DB)
              for place in (None, county)}
    mine, theirs = ({**new_site, OWNER: owner, qry.ID: qry.add_site(
        new_site, owner, db=dbc.TEST_DB)} for owner in (ME, SOMEONE_ELSE))
    for place, sites in loaded.items():
        for owner, own in ((ME, [mine]), (SOMEONE_ELSE, [theirs]),
                           ('nobody yet', []), (None, [])):
            assert qry.get_sites(place, owner, db=dbc.TEST_DB) == sites + own


def test_an_edit_keeps_the_owner(new_site):
    """And can't change it, not even to the same one."""
    site_id = qry.add_site(new_site, ME, db=dbc.TEST_DB)
    changes = {qry.CAPACITY: new_site[qry.CAPACITY] + 1}
    assert qry.update_site(site_id, changes, db=dbc.TEST_DB)
    for owner in (ME, SOMEONE_ELSE, None):
        with pytest.raises(ValueError):
            qry.update_site(site_id, {OWNER: owner}, db=dbc.TEST_DB)
    assert qry.get_site(site_id, db=dbc.TEST_DB) == {
        **new_site, **changes, OWNER: ME, qry.ID: site_id}


def test_how_many_sites_an_account_can_have(new_site):
    ids = [qry.add_site(new_site, ME, db=dbc.TEST_DB)
           for _ in range(sites_qry.MAX_OWN_SITES)]
    stored = qry.get_sites(owner=ME, db=dbc.TEST_DB)
    with pytest.raises(ValueError, match=str(sites_qry.MAX_OWN_SITES)):
        qry.add_site(new_site, ME, db=dbc.TEST_DB)
    assert qry.get_sites(owner=ME, db=dbc.TEST_DB) == stored
    assert qry.add_site(new_site, SOMEONE_ELSE, db=dbc.TEST_DB)
    assert qry.delete_site(ids[0], db=dbc.TEST_DB)
    assert qry.add_site(new_site, ME, db=dbc.TEST_DB)


def test_update_site_changes_only_those_fields(new_site):
    site_id = qry.add_site(new_site, db=dbc.TEST_DB)
    assert qry.update_site(site_id, {}, db=dbc.TEST_DB)  # nothing to change
    fill_cache()
    changes = {qry.CAPACITY: new_site[qry.CAPACITY] + 1,
               qry.AVAILABILITY: OPEN_HOURS}
    assert qry.update_site(site_id, changes, db=dbc.TEST_DB)
    assert cache.size() == 0
    assert qry.get_site(site_id, db=dbc.TEST_DB) == {**new_site, **changes,
                                                     qry.ID: site_id}


def test_a_sites_hours_can_be_cleared(new_site):
    """By setting them to None, since an update can't remove a field."""
    site_id = qry.add_site({**new_site, qry.AVAILABILITY: OPEN_HOURS},
                           db=dbc.TEST_DB)
    cleared = {qry.AVAILABILITY: None}
    assert qry.update_site(site_id, cleared, db=dbc.TEST_DB)
    assert qry.get_site(site_id, db=dbc.TEST_DB) == {**new_site, **cleared,
                                                     qry.ID: site_id}


def test_get_hours(new_site):
    """Only of the sites asked for that exist and have hours."""
    with_hours, others, cleared, without = [
        qry.add_site({**new_site, **hours}, db=dbc.TEST_DB) for hours in (
            {qry.AVAILABILITY: OPEN_HOURS}, {qry.AVAILABILITY: OPEN_HOURS},
            {qry.AVAILABILITY: None}, {})]
    asked_for = [with_hours, cleared, without, str(ObjectId()), NOT_AN_ID]
    assert qry.get_hours(asked_for, db=dbc.TEST_DB) == {with_hours: OPEN_HOURS}
    assert qry.get_hours([], db=dbc.TEST_DB) == {}


def test_a_site_with_a_blank_address_can_be_updated(new_site):
    """Some sources give no address."""
    site = next(site for site in qry.get_sites(db=dbc.TEST_DB)
                if not site[qry.ADDRESS])
    changes = {qry.CAPACITY: site[qry.CAPACITY] + 1}
    assert qry.update_site(site[qry.ID], changes, db=dbc.TEST_DB)
    assert qry.get_site(site[qry.ID], db=dbc.TEST_DB) == {**site, **changes}


@pytest.fixture
def far_away(new_site):
    """Changes that move new_site to a county of its state that is far."""
    area = max(areas_load.read_areas(), key=lambda area: distance_km(
        area[dbc.LOCATION], new_site[dbc.LOCATION]))
    return {qry.COUNTY_FIPS: area[areas_qry.COUNTY_FIPS],
            dbc.LOCATION: area[dbc.LOCATION]}


@pytest.fixture
def meanwhile(monkeypatch):
    """Make something happen once, after an edit is checked and before it's
    saved."""
    def arrange(action):
        check = qry._check

        def then_act(site, db):
            check(site, db)
            monkeypatch.setattr(qry, '_check', check)
            action()
        monkeypatch.setattr(qry, '_check', then_act)
    return arrange


def test_two_edits_at_the_same_moment(new_site, meanwhile):
    """Both are saved, if they can go together."""
    site_id = qry.add_site(new_site, ME, db=dbc.TEST_DB)
    first, second = {qry.NAME: 'First'}, {qry.CAPACITY: 1}
    meanwhile(lambda: qry.update_site(site_id, first, db=dbc.TEST_DB))
    assert qry.update_site(site_id, second, db=dbc.TEST_DB)
    assert qry.get_site(site_id, db=dbc.TEST_DB) == {
        **new_site, **first, **second, qry.ID: site_id, OWNER: ME}


def test_two_edits_that_cannot_go_together(new_site, far_away, meanwhile):
    """
    One moves a site to another county, and the other within its own. Both
    are valid, but not together, so the second is refused.
    """
    site_id = qry.add_site(new_site, db=dbc.TEST_DB)
    here = {dbc.LOCATION: new_site[dbc.LOCATION]}
    meanwhile(lambda: qry.update_site(site_id, far_away, db=dbc.TEST_DB))
    with pytest.raises(ValueError, match=qry.TOO_FAR):
        qry.update_site(site_id, here, db=dbc.TEST_DB)
    assert qry.get_site(site_id, db=dbc.TEST_DB) == {
        **new_site, **far_away, qry.ID: site_id}


def test_a_site_deleted_during_an_edit(new_site, meanwhile):
    site_id = qry.add_site(new_site, db=dbc.TEST_DB)
    meanwhile(lambda: qry.delete_site(site_id, db=dbc.TEST_DB))
    assert not qry.update_site(site_id, {qry.CAPACITY: 1}, db=dbc.TEST_DB)
    assert qry.get_site(site_id, db=dbc.TEST_DB) is None


def test_delete_site(new_site):
    site_id = qry.add_site(new_site, db=dbc.TEST_DB)
    fill_cache()
    assert qry.delete_site(site_id, db=dbc.TEST_DB)
    assert cache.size() == 0
    assert qry.get_site(site_id, db=dbc.TEST_DB) is None


@pytest.mark.parametrize('site_id', [NOT_AN_ID, str(ObjectId())])
def test_an_id_with_no_site(loaded_candidates, site_id):
    """A malformed id, and a well-formed one no site has."""
    assert qry.get_site(site_id, db=dbc.TEST_DB) is None
    assert qry.update_site(site_id, {}, db=dbc.TEST_DB) is False
    assert qry.delete_site(site_id, db=dbc.TEST_DB) is False


def test_invalid_sites_are_not_added(new_site, bad_changes):
    count = len(qry.get_sites(db=dbc.TEST_DB))
    no_name = {k: v for k, v in new_site.items() if k != qry.NAME}
    for site in [no_name] + [{**new_site, **c} for c in bad_changes]:
        with pytest.raises(ValueError):
            qry.add_site(site, db=dbc.TEST_DB)
    assert len(qry.get_sites(db=dbc.TEST_DB)) == count


def test_invalid_changes_are_not_made(new_site, bad_changes):
    site_id = qry.add_site(new_site, db=dbc.TEST_DB)
    for changes in bad_changes:
        with pytest.raises(ValueError):
            qry.update_site(site_id, changes, db=dbc.TEST_DB)
    assert qry.get_site(site_id, db=dbc.TEST_DB) == {**new_site,
                                                     qry.ID: site_id}
