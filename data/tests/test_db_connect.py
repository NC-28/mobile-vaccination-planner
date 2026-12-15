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
