"""Tests for data/db_connect.py.

These run against the local MongoDB server and a separate test database,
so the app's real data is never touched. Cloud mode is tested with a
patched MongoClient, so it doesn't need a running server.
"""
from unittest.mock import patch

import pymongo as pm
import pytest

import data.db_connect as dbc
from geo.distance import distance_km
from geo.points import make_point

CLOUD_URI = 'mongodb://127.0.0.1:27017/'

TEST_COLLECTION = 'db_connect_tests'
TEST_DOC = {'name': 'Test site', 'capacity': 100}


@pytest.fixture
def no_client(monkeypatch):
    """Reset the shared client, as if connect_db() was never called.

    Closes any connection the test opened.
    """
    monkeypatch.setattr(dbc, 'client', None)
    yield
    if dbc.client is not None:
        dbc.client.close()


@patch('data.db_connect.pm.MongoClient')
def test_connect_cloud_uses_mongo_uri(mock_client, monkeypatch, no_client):
    """Cloud mode connects to the server named in MONGO_URI."""
    monkeypatch.setenv('CLOUD_MONGO', dbc.CLOUD)
    monkeypatch.setenv(dbc.MONGO_URI, CLOUD_URI)
    dbc.connect_db()
    # fake client, so check it got the uri from MONGO_URI
    mock_client.assert_called_once_with(CLOUD_URI)


def test_connect_cloud_without_uri(monkeypatch, no_client):
    """Cloud mode without MONGO_URI raises ValueError and stays unconnected."""
    monkeypatch.setenv('CLOUD_MONGO', dbc.CLOUD)
    monkeypatch.delenv(dbc.MONGO_URI, raising=False)
    with pytest.raises(ValueError):
        dbc.connect_db()
    assert dbc.client is None


@pytest.fixture
def not_connected(monkeypatch, no_client):
    """Seed a test collection with TEST_DOC, leaving db_connect unconnected.

    Seeds through a separate client, so db_connect has no connection until
    the test itself makes one. Drops the collection afterwards.
    """
    monkeypatch.setenv('CLOUD_MONGO', dbc.LOCAL)
    seeder = pm.MongoClient(serverSelectionTimeoutMS=500)

    coll = seeder[dbc.TEST_DB][TEST_COLLECTION]
    coll.delete_many({})
    coll.insert_one(dict(TEST_DOC))
    yield
    seeder[dbc.TEST_DB].drop_collection(TEST_COLLECTION)
    seeder.close()


def test_read_connects(not_connected):
    """read() connects on its own, without connect_db() being called first."""
    assert dbc.read(TEST_COLLECTION, db=dbc.TEST_DB) == [TEST_DOC]


def test_create_many_then_drop(monkeypatch, no_client):
    monkeypatch.setenv('CLOUD_MONGO', dbc.LOCAL)
    docs = [dict(TEST_DOC), dict(TEST_DOC)]

    dbc.create_many(TEST_COLLECTION, docs, db=dbc.TEST_DB)
    assert len(dbc.read(TEST_COLLECTION, db=dbc.TEST_DB)) == len(docs)
    dbc.drop(TEST_COLLECTION, db=dbc.TEST_DB)
    assert dbc.read(TEST_COLLECTION, db=dbc.TEST_DB) == []


def test_read_distinct(not_connected):
    """Each value once, however many docs have it."""
    other = {**TEST_DOC, 'name': 'Another site'}
    for doc in (TEST_DOC, other, other):
        dbc.create(TEST_COLLECTION, dict(doc), db=dbc.TEST_DB)
    names = dbc.read_distinct(TEST_COLLECTION, 'name', db=dbc.TEST_DB)
    assert sorted(names) == sorted([TEST_DOC['name'], other['name']])


def test_delete_many(not_connected):
    """Every doc that matches, and no others."""
    other = {**TEST_DOC, 'name': 'Another site'}
    for doc in (TEST_DOC, other):
        dbc.create(TEST_COLLECTION, dict(doc), db=dbc.TEST_DB)
    matching = dbc.read(TEST_COLLECTION, db=dbc.TEST_DB, filt=TEST_DOC)
    assert len(matching) > 1
    assert dbc.delete_many(TEST_COLLECTION, TEST_DOC,
                           db=dbc.TEST_DB) == len(matching)
    assert dbc.read(TEST_COLLECTION, db=dbc.TEST_DB) == [other]


NOT_AN_ID = 'not an id'


def test_id_filter_finds_a_doc_by_its_string_id(monkeypatch, no_client):
    """A string that isn't an ObjectId matches nothing instead of raising."""
    monkeypatch.setenv('CLOUD_MONGO', dbc.LOCAL)
    doc_id = str(dbc.create(TEST_COLLECTION, dict(TEST_DOC),
                            db=dbc.TEST_DB).inserted_id)
    found = dbc.read_one(TEST_COLLECTION, dbc.id_filter(doc_id),
                         db=dbc.TEST_DB)
    not_found = dbc.read_one(TEST_COLLECTION, dbc.id_filter(NOT_AN_ID),
                             db=dbc.TEST_DB)
    dbc.drop(TEST_COLLECTION, db=dbc.TEST_DB)
    assert found == {dbc.MONGO_ID: doc_id, **TEST_DOC}
    assert not_found is None


BIGGEST_INT = 2 ** 63 - 1  # in MongoDB


@pytest.mark.parametrize('value', [
    pytest.param(BIGGEST_INT + 1, id='too big a number'),
    pytest.param({'a\0b': 1}, id='null byte in a name'),
    pytest.param('x' * 17_000_000, id='too big a doc'),
])
def test_a_doc_mongodb_cannot_store(not_connected, value):
    """create() and update() raise ValueError, and store nothing."""
    with pytest.raises(ValueError):
        dbc.create(TEST_COLLECTION, {'value': value}, db=dbc.TEST_DB)
    with pytest.raises(ValueError):
        dbc.update(TEST_COLLECTION, {}, {'value': value}, db=dbc.TEST_DB)
    assert dbc.read(TEST_COLLECTION, db=dbc.TEST_DB) == [TEST_DOC]


def test_other_database_errors_are_not_value_errors(not_connected):
    """A repeated _id, and changing one, aren't docs it can't store."""
    doc = dbc.get_collection(TEST_COLLECTION, db=dbc.TEST_DB).find_one()
    with pytest.raises(pm.errors.PyMongoError):
        dbc.create(TEST_COLLECTION, doc, db=dbc.TEST_DB)
    with pytest.raises(pm.errors.PyMongoError):
        dbc.update(TEST_COLLECTION, {}, {dbc.MONGO_ID: 1}, db=dbc.TEST_DB)


GEO_COLLECTION = 'db_connect_geo_tests'
INDEX = 'i'
# NYU Tandon, Brooklyn, NY.
LAT, LON = 40.6943708, -73.9865765
ORIGIN = make_point(LAT, LON)


@pytest.fixture
def geo_docs(monkeypatch, no_client):
    """Docs about 1.1 km apart going north from ORIGIN, geo-indexed."""
    monkeypatch.setenv('CLOUD_MONGO', dbc.LOCAL)
    docs = [{INDEX: i, dbc.LOCATION: make_point(LAT + i / 100, LON)}
            for i in range(10)]
    dbc.create_many(GEO_COLLECTION, [dict(d) for d in docs], db=dbc.TEST_DB)
    dbc.create_geo_index(GEO_COLLECTION, db=dbc.TEST_DB)
    yield docs
    dbc.drop(GEO_COLLECTION, db=dbc.TEST_DB)


def test_read_within_matches_python_distances(geo_docs):
    radius_km = 5

    def km(doc):
        return distance_km(ORIGIN, doc[dbc.LOCATION])

    expected = sorted((d for d in geo_docs if km(d) <= radius_km), key=km)
    found = dbc.read_within(GEO_COLLECTION, ORIGIN, radius_km, db=dbc.TEST_DB)
    assert found == expected


def test_read_nearest_matches_python_distances(geo_docs):
    point = make_point(LAT + 0.042, LON)  # between two docs

    def km(doc):
        return distance_km(point, doc[dbc.LOCATION])

    last = geo_docs[-1]
    assert dbc.read_nearest(GEO_COLLECTION, point,
                            db=dbc.TEST_DB) == min(geo_docs, key=km)
    assert dbc.read_nearest(GEO_COLLECTION, point, db=dbc.TEST_DB,
                            filt={INDEX: last[INDEX]}) == last
    assert dbc.read_nearest(GEO_COLLECTION, point, db=dbc.TEST_DB,
                            filt={INDEX: len(geo_docs)}) is None


PLACES = [{'name': f'Place {n}', dbc.LOCATION: make_point(n, n)}
          for n in range(6)]
# One is gone, one has changed, and one is new
LATER = [*PLACES[1:5], {**PLACES[5], 'capacity': 100},
         {**PLACES[0], 'name': 'New'}]


@pytest.fixture
def no_places(monkeypatch, no_client):
    """Start and end without the test collection."""
    monkeypatch.setenv('CLOUD_MONGO', dbc.LOCAL)
    dbc.drop(TEST_COLLECTION, db=dbc.TEST_DB)
    yield
    dbc.drop(TEST_COLLECTION, db=dbc.TEST_DB)


@pytest.fixture(params=[False, True], ids=['made ids', 'own ids'])
def load(request, no_places):
    """
    Loads places into the test collection. They get an _id from MongoDB or,
    as a state does, bring their own.
    """
    def load_places(places, filt=None):
        own_id = [{dbc.MONGO_ID: str(place[dbc.LOCATION])}
                  if request.param else {} for place in places]
        return dbc.load_docs(
            TEST_COLLECTION, [{**place, **doc_id}
                              for place, doc_id in zip(places, own_id)],
            filt, db=dbc.TEST_DB)
    return load_places


def in_collection(no_id=True):
    return dbc.read(TEST_COLLECTION, db=dbc.TEST_DB, no_id=no_id)


def same(docs, others):
    """Whether both have the same docs, as often, in any order."""
    return sorted(map(str, docs)) == sorted(map(str, others))


def test_load_docs_writes_only_what_differs(load):
    assert load(PLACES) == (len(PLACES), 0)
    before = in_collection(no_id=False)
    assert load(PLACES) == (0, 0)
    assert in_collection(no_id=False) == before
    written, _ = load(LATER)
    assert written == len([doc for doc in LATER if doc not in PLACES])
    assert same(in_collection(), LATER)
    after = in_collection(no_id=False)
    unchanged = [doc for doc in before if doc['name'] in
                 {place['name'] for place in PLACES if place in LATER}]
    assert unchanged and all(doc in after for doc in unchanged)
    assert load(LATER) == (0, 0)


def test_load_docs_makes_the_index(load):
    load(PLACES)
    for place in PLACES:
        assert dbc.read_nearest(TEST_COLLECTION, place[dbc.LOCATION],
                                db=dbc.TEST_DB) == place


def test_load_docs_leaves_the_others_alone(load):
    """Those that the filter doesn't find, also one just like a place."""
    other = {**PLACES[0], 'owner': 'someone'}
    dbc.create(TEST_COLLECTION, dict(other), db=dbc.TEST_DB)
    load(PLACES, {'owner': None})
    load(LATER, {'owner': None})
    assert same(in_collection(), [*LATER, other])


def test_load_docs_keeps_places_that_are_the_same(no_places):
    """Two pharmacies in the listing are."""
    for places in ([PLACES[0]] * 3, [PLACES[0]] * 2):
        dbc.load_docs(TEST_COLLECTION, [dict(place) for place in places],
                      db=dbc.TEST_DB)
        assert in_collection() == places


def test_load_docs_goes_by_the_ids_that_docs_bring(no_places):
    """Areas and counties are looked up by theirs."""
    place = {**PLACES[0], dbc.MONGO_ID: 'its own'}
    dbc.create(TEST_COLLECTION, {**place, dbc.MONGO_ID: 'another'},
               db=dbc.TEST_DB)
    dbc.load_docs(TEST_COLLECTION, [dict(place)], db=dbc.TEST_DB)
    assert in_collection(no_id=False) == [place]


def test_load_docs_refuses_two_docs_with_one_id(no_places):
    """Otherwise each load would put the other one in its place."""
    one, other = [{**place, dbc.MONGO_ID: 'the same'} for place in PLACES[:2]]
    dbc.load_docs(TEST_COLLECTION, [dict(one)], db=dbc.TEST_DB)
    with pytest.raises(ValueError, match=dbc.SAME_ID):
        dbc.load_docs(TEST_COLLECTION, [other, one], db=dbc.TEST_DB)
    assert in_collection(no_id=False) == [one]


def test_nobody_misses_a_place_that_stays(load, monkeypatch):
    """Look after every write of a load."""
    load(PLACES)
    seen = []

    def then_look(write):
        def wrapper(*args, **kwargs):
            result = write(*args, **kwargs)
            seen.append({doc['name'] for doc in in_collection()})
            return result
        return wrapper
    for name in ('bulk_write', 'insert_many', 'insert_one', 'replace_one',
                 'delete_many', 'delete_one', 'drop'):
        monkeypatch.setattr(pm.collection.Collection, name,
                            then_look(getattr(pm.collection.Collection, name)))
    load(LATER)
    stay = {doc['name'] for doc in PLACES} & {doc['name'] for doc in LATER}
    assert seen and all(names >= stay for names in seen)


def test_a_load_that_breaks_off(load):
    """Nothing is deleted yet, and loading again puts it right."""
    load(PLACES)
    nowhere = {'name': 'Nowhere', dbc.LOCATION: {
        'type': 'Point', 'coordinates': [500, 500]}}
    with pytest.raises(pm.errors.BulkWriteError):
        load([*LATER, nowhere])
    assert {doc['name'] for doc in in_collection()} >= {
        doc['name'] for doc in PLACES[1:]}
    load(LATER)
    assert same(in_collection(), LATER)


def test_there_is_nothing_to_load(load):
    load(PLACES)
    with pytest.raises(ValueError, match=TEST_COLLECTION):
        load([])
    assert same(in_collection(), PLACES)
