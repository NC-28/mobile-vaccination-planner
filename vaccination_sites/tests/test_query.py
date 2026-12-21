import math

import pytest
from bson import ObjectId

import access.cache as cache
import areas.load as areas_load
import areas.query as areas_qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import vaccination_sites.query as qry
from data.checks import MAX_TEXT
from geo.distance import EARTH_RADIUS_KM, distance_km, latitude
from geo.points import make_point, to_lat_lon
from security.security import OWNER

RADIUS_KM = 5  # the default service radius
NOT_AN_ID = 'not an id'
ME, SOMEONE_ELSE = 'planner', 'plan'


# every site comes back with a string id and no _id
def test_get_sites_gives_each_site_an_id(loaded_sites):
    sites = qry.get_sites(db=dbc.TEST_DB)
    assert sites
    ids = [site[qry.ID] for site in sites]
    assert all(isinstance(site_id, str) for site_id in ids)
    assert len(set(ids)) == len(ids)
    assert all(dbc.MONGO_ID not in site for site in sites)


# a county only returns its own sites
def test_get_sites_by_county(loaded_sites):
    all_sites = qry.get_sites(db=dbc.TEST_DB)
    county = all_sites[0][qry.COUNTY_FIPS]
    sites = qry.get_sites(county, db=dbc.TEST_DB)
    assert 0 < len(sites) < len(all_sites)
    assert all(site[qry.COUNTY_FIPS] == county for site in sites)


@pytest.fixture(scope='module')
def area_counties():
    """Every county that has areas."""
    return sorted({area[areas_qry.COUNTY_FIPS]
                   for area in areas_load.read_areas()})


def test_providers_follow_the_contract(indexed_areas, indexed_counties,
                                       loaded_sites, area_counties):
    """docs/access_contract.md: {id, active, location}, id the site's."""
    sites = {site[dbc.MONGO_ID]: site
             for site in dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB,
                                  no_id=False)}
    for county_fips in area_counties:
        for provider in qry.get_access_providers(county_fips, RADIUS_KM,
                                                 db=dbc.TEST_DB):
            site = sites[provider[qry.ID]]
            assert provider == {qry.ID: site[dbc.MONGO_ID],
                                qry.ACTIVE: site[qry.ACTIVE],
                                dbc.LOCATION: site[dbc.LOCATION]}


def test_providers_include_every_site_an_area_can_reach(
        indexed_areas, indexed_counties, loaded_sites, area_counties):
    """
    MongoDB, queried around every area, gives the sites each area can
    reach, so this doesn't rely on the query's own reach calculation.
    """
    for county_fips in area_counties:
        found = {provider[qry.ID] for provider in qry.get_access_providers(
            county_fips, RADIUS_KM, db=dbc.TEST_DB)}
        for area in areas_qry.get_areas(county_fips, db=dbc.TEST_DB):
            near = dbc.read_within(qry.SITES_COLLECTION, area[dbc.LOCATION],
                                   RADIUS_KM, db=dbc.TEST_DB, no_id=False)
            assert {site[dbc.MONGO_ID] for site in near} <= found


def test_inactive_sites_are_still_providers(indexed_areas, indexed_counties,
                                            loaded_sites, area_counties):
    """The access code skips inactive providers itself."""
    county_fips = area_counties[0]
    site_id = qry.get_access_providers(county_fips, RADIUS_KM,
                                       db=dbc.TEST_DB)[0][qry.ID]
    dbc.update(qry.SITES_COLLECTION, {dbc.MONGO_ID: ObjectId(site_id)},
               {qry.ACTIVE: False}, db=dbc.TEST_DB)
    found = {provider[qry.ID]: provider
             for provider in qry.get_access_providers(county_fips, RADIUS_KM,
                                                      db=dbc.TEST_DB)}
    assert found[site_id][qry.ACTIVE] is False


def test_a_county_without_areas_has_no_providers(indexed_areas, loaded_sites,
                                                 area_counties):
    """Out-of-state sites have counties, but those counties have no areas."""
    sites = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB)
    county_fips = min({site[qry.COUNTY_FIPS] for site in sites}
                      - set(area_counties))
    assert qry.get_access_providers(county_fips, RADIUS_KM,
                                    db=dbc.TEST_DB) == []


@pytest.fixture(scope='module')
def search_points():
    """The first area of each county with areas, as places to search from."""
    points = {}
    for area in areas_load.read_areas():
        points.setdefault(area[areas_qry.COUNTY_FIPS], area[dbc.LOCATION])
    return list(points.values())


def as_providers(sites):
    """The contract providers for sites, keyed by id."""
    return {site[dbc.MONGO_ID]: {qry.ID: site[dbc.MONGO_ID],
                                 qry.ACTIVE: site[qry.ACTIVE],
                                 dbc.LOCATION: site[dbc.LOCATION]}
            for site in sites}


def nearest_km(point, sites):
    return min(distance_km(point, site[dbc.LOCATION]) for site in sites
               if site[qry.ACTIVE])


def test_nearest_provider_is_the_nearest_active_site(loaded_sites,
                                                     search_points):
    """Distances, not ids, are compared: sites can share a location."""
    sites = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    providers = as_providers(sites)
    for point in search_points:
        found = qry.get_nearest_provider(point, db=dbc.TEST_DB)
        assert found == providers[found[qry.ID]]
        assert distance_km(point, found[dbc.LOCATION]) == nearest_km(point,
                                                                     sites)


def test_an_inactive_site_is_never_the_nearest(loaded_sites, search_points):
    point = search_points[0]
    nearest = qry.get_nearest_provider(point, db=dbc.TEST_DB)
    dbc.update(qry.SITES_COLLECTION, dbc.id_filter(nearest[qry.ID]),
               {qry.ACTIVE: False}, db=dbc.TEST_DB)
    sites = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB, no_id=False)
    found = qry.get_nearest_provider(point, db=dbc.TEST_DB)
    assert found[qry.ID] != nearest[qry.ID]
    assert distance_km(point, found[dbc.LOCATION]) == nearest_km(point, sites)


def test_with_no_active_site_there_is_no_nearest_provider(loaded_sites):
    site = dbc.read(qry.SITES_COLLECTION, db=dbc.TEST_DB)[0]
    dbc.drop(qry.SITES_COLLECTION, db=dbc.TEST_DB)
    dbc.create(qry.SITES_COLLECTION, {**site, qry.ACTIVE: False},
               db=dbc.TEST_DB)
    dbc.create_geo_index(qry.SITES_COLLECTION, db=dbc.TEST_DB)
    assert qry.get_nearest_provider(site[dbc.LOCATION], db=dbc.TEST_DB) is None


def test_own_sites_only_give_their_owner_access(new_site, indexed_areas):
    """
    For everyone else, they aren't in range and aren't the nearest, though
    they are right on the spot.
    """
    county = new_site[qry.COUNTY_FIPS]
    # the spot farthest from any loaded site
    spot = max((area[dbc.LOCATION] for area in areas_qry.get_areas(
        county, db=dbc.TEST_DB)), key=lambda point: distance_km(
            point, qry.get_nearest_provider(point, db=dbc.TEST_DB)
            [dbc.LOCATION]))

    def found(owner):
        """The ids that each lookup gives."""
        return [{site[qry.ID] for site in sites} for sites in (
            [qry.get_nearest_provider(spot, owner, db=dbc.TEST_DB)],
            qry.get_providers_within(spot, RADIUS_KM, owner, db=dbc.TEST_DB),
            qry.get_access_providers(county, RADIUS_KM, owner,
                                     db=dbc.TEST_DB))]
    before = found(None)
    own = {owner: qry.add_site({**new_site, dbc.LOCATION: spot}, owner,
                               db=dbc.TEST_DB) for owner in (ME, SOMEONE_ELSE)}
    for owner, site_id in own.items():
        nearest, within, reachable = found(owner)
        assert nearest == {site_id}
        assert within == before[1] | {site_id}
        assert reachable == before[2] | {site_id}
    assert found(None) == found('nobody yet') == before


def fill_cache():
    cache.put(cache.make_key([], [], RADIUS_KM), [])


@pytest.fixture
def new_site(indexed_counties, loaded_sites, area_counties):
    """A copy of a loaded New York site, to add through add_site."""
    return next(site for site in dbc.read(qry.SITES_COLLECTION,
                                          db=dbc.TEST_DB)
                if site[qry.COUNTY_FIPS] in area_counties)


@pytest.fixture
def bad_changes(new_site):
    """Changes that each make new_site invalid."""
    counties = counties_load.read_counties()
    own = next(c for c in counties
               if c[dbc.MONGO_ID] == new_site[qry.COUNTY_FIPS])
    other_state = next(c for c in counties if c[counties_qry.STATE_FIPS]
                       != new_site[qry.STATE_FIPS])
    far = next(c for c in counties
               if distance_km(c[dbc.LOCATION], own[dbc.LOCATION])
               > counties_qry.MAX_KM_FROM_COUNTY)
    return [{qry.ID: NOT_AN_ID},
            {OWNER: SOMEONE_ELSE},
            {OWNER: None},
            {dbc.LOCATION: None},
            {qry.CAPACITY: -1},
            {qry.CAPACITY: True},
            {qry.ACTIVE: 1},
            {qry.NAME: None},
            {qry.NAME: ' '},
            *({field: 'x' * (MAX_TEXT + 1)} for field in qry.TEXT_FIELDS),
            # a MongoDB query that matches the site's own county
            {qry.COUNTY_FIPS: {'$eq': new_site[qry.COUNTY_FIPS]}},
            {qry.COUNTY_FIPS: other_state[dbc.MONGO_ID]},
            {dbc.LOCATION: far[dbc.LOCATION]}]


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
           for _ in range(qry.MAX_OWN_SITES)]
    stored = qry.get_sites(owner=ME, db=dbc.TEST_DB)
    with pytest.raises(ValueError, match=str(qry.MAX_OWN_SITES)):
        qry.add_site(new_site, ME, db=dbc.TEST_DB)
    assert qry.get_sites(owner=ME, db=dbc.TEST_DB) == stored
    assert qry.add_site(new_site, SOMEONE_ELSE, db=dbc.TEST_DB)
    assert qry.delete_site(ids[0], db=dbc.TEST_DB)
    assert qry.add_site(new_site, ME, db=dbc.TEST_DB)


def test_update_site_changes_only_those_fields(new_site):
    site_id = qry.add_site(new_site, db=dbc.TEST_DB)
    assert qry.update_site(site_id, {}, db=dbc.TEST_DB)  # nothing to change
    fill_cache()
    changes = {qry.ACTIVE: not new_site[qry.ACTIVE]}
    assert qry.update_site(site_id, changes, db=dbc.TEST_DB)
    assert cache.size() == 0
    assert qry.get_site(site_id, db=dbc.TEST_DB) == {**new_site, **changes,
                                                     qry.ID: site_id}


@pytest.fixture
def far_away(new_site):
    """Changes that move new_site to a county of its state that is far."""
    county = next(c for c in counties_load.read_counties()
                  if c[counties_qry.STATE_FIPS] == new_site[qry.STATE_FIPS]
                  and distance_km(c[dbc.LOCATION], new_site[dbc.LOCATION])
                  > 2 * counties_qry.MAX_KM_FROM_COUNTY)
    return {qry.COUNTY_FIPS: county[dbc.MONGO_ID],
            dbc.LOCATION: county[dbc.LOCATION]}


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
def test_an_id_with_no_site(loaded_sites, site_id):
    """A malformed id, and a well-formed one no site has."""
    assert qry.get_site(site_id, db=dbc.TEST_DB) is None
    assert qry.update_site(site_id, {}, db=dbc.TEST_DB) is False
    assert qry.delete_site(site_id, db=dbc.TEST_DB) is False


def test_a_site_in_a_state_that_is_off(new_site, indexed_areas):
    """Near its county's center, though the database has none of its areas."""
    on = {area[counties_qry.STATE_FIPS] for area in areas_load.read_areas()}
    county = next(county for county in counties_load.read_counties()
                  if county[counties_qry.STATE_FIPS] not in on)
    site = {**new_site, qry.STATE_FIPS: county[counties_qry.STATE_FIPS],
            qry.COUNTY_FIPS: county[counties_qry.FIPS],
            dbc.LOCATION: county[dbc.LOCATION]}
    site_id = qry.add_site(site, db=dbc.TEST_DB)
    assert qry.get_site(site_id, db=dbc.TEST_DB) == {**site, qry.ID: site_id}


def test_a_site_exactly_at_the_limit(new_site, indexed_areas):
    """
    Due north of its county's northernmost area, as far as
    MAX_KM_FROM_COUNTY allows to the last bit, a site is added. A bit
    farther, it's refused: the center and the other areas are farther still.
    """
    north = max((area[dbc.LOCATION] for area in areas_load.read_areas()
                 if area[areas_qry.COUNTY_FIPS] == new_site[qry.COUNTY_FIPS]),
                key=latitude)
    lat, lon = to_lat_lon(north)

    def farther(edge):
        return math.nextafter(edge, 90)

    edge = lat + math.degrees(counties_qry.MAX_KM_FROM_COUNTY
                              / EARTH_RADIUS_KM)
    while (distance_km(make_point(edge, lon), north)
           > counties_qry.MAX_KM_FROM_COUNTY):
        edge = math.nextafter(edge, -90)
    while (distance_km(make_point(farther(edge), lon), north)
           <= counties_qry.MAX_KM_FROM_COUNTY):
        edge = farther(edge)
    site = {**new_site, dbc.LOCATION: make_point(edge, lon)}
    site_id = qry.add_site(site, db=dbc.TEST_DB)
    assert qry.get_site(site_id, db=dbc.TEST_DB) == {**site, qry.ID: site_id}
    beyond = {**new_site, dbc.LOCATION: make_point(farther(edge), lon)}
    with pytest.raises(ValueError, match=qry.TOO_FAR):
        qry.add_site(beyond, db=dbc.TEST_DB)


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
