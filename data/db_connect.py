"""
All interaction with MongoDB should be through this file!
We may be required to use a new database at any point.

Environment variables:
    CLOUD_MONGO: "1" to use the cloud database, "0" (default) for local.
    MONGO_URI: the full connection string for the cloud database,
        e.g. mongodb+srv://<user>:<password>@<cluster-host>/
        Required when CLOUD_MONGO is "1". Never commit it.
    See .env.example in the repo root.
"""
import json
import os
from collections import defaultdict
from functools import wraps

import pymongo as pm
from bson import ObjectId
from bson.errors import InvalidDocument
from pymongo.errors import DuplicateKeyError

from geo.distance import km_to_meters

LOCAL = "0"
CLOUD = "1"

MONGO_URI = 'MONGO_URI'

SE_DB = 'seDB'
# Database tests use this separate database, so they never touch real data.
TEST_DB = 'seDB_test'

client = None

MONGO_ID = '_id'
LOCATION = 'location'

# MongoDB geo query operators
NEAR = '$near'
GEOMETRY = '$geometry'
MAX_DISTANCE = '$maxDistance'

NOT_STORABLE = "MongoDB can't store this"
NO_DOCS = 'There is nothing to load, so nothing was changed, for'
SAME_ID = 'Some have the same id, so nothing was changed, for'

# What create() raises if a doc with the same _id is already stored
DuplicateError = DuplicateKeyError


def connect_db():
    """
    This provides a uniform way to connect to the DB across all uses.
    Returns a mongo client object... maybe we shouldn't?
    Also set global client variable.
    We should probably either return a client OR set a
    client global.
    """
    global client
    if client is None:  # not connected yet!
        print('Setting client because it is None.')
        # strip() so values sourced from a CRLF .env (which end in \r)
        # still match instead of silently falling back to local
        if os.environ.get('CLOUD_MONGO', LOCAL).strip() == CLOUD:
            uri = os.environ.get(MONGO_URI, '').strip()
            if not uri:
                raise ValueError(f'You must set {MONGO_URI} '
                                 + 'to use Mongo in the cloud.')
            # the first host, from after the password's '@'
            host = uri.split('@')[-1].split('/')[0].split(',')[0]
            print(f'Connecting to Mongo in the cloud: {host}')
            client = pm.MongoClient(uri)
        else:
            print('Connecting to Mongo locally: '
                  + f'{pm.MongoClient.HOST}:{pm.MongoClient.PORT}')
            client = pm.MongoClient()
    return client


def require_db(fn):
    """
    Ensure a MongoDB connection exists before the decorated function runs.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        connect_db()
        return fn(*args, **kwargs)
    return wrapper


def check_storable(fn):
    """
    Make a write raise ValueError, with the reason, for a value that can't
    be put in MongoDB's format, such as a number too big for it. Any other
    error is raised as it is.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (OverflowError, InvalidDocument) as err:
            raise ValueError(f'{NOT_STORABLE}: {err}') from err
    return wrapper


@require_db
def get_collection(collection, db=SE_DB):
    """
    Return a collection, for callers that need to use it directly.
    """
    return client[db][collection]


def convert_mongo_id(doc: dict):
    if MONGO_ID in doc:
        # Convert mongo ID to a string so it works as JSON
        doc[MONGO_ID] = str(doc[MONGO_ID])


def id_filter(doc_id):
    """
    Return a filter for the doc whose generated _id has this string form.
    A string that isn't an ObjectId gives a filter that matches nothing.
    """
    return {MONGO_ID: ObjectId(doc_id) if ObjectId.is_valid(doc_id) else None}


@require_db
@check_storable
def create(collection, doc, db=SE_DB):
    """
    Insert a single doc into collection.
    """
    print(f'{db=}')
    return client[db][collection].insert_one(doc)


@require_db
def create_many(collection, docs, db=SE_DB):
    """
    Insert a list of docs into collection in one call.
    """
    return client[db][collection].insert_many(docs)


@require_db
def read_one(collection, filt, db=SE_DB):
    """
    Find with a filter and return on the first doc found.
    Return None if not found.
    """
    for doc in client[db][collection].find(filt):
        convert_mongo_id(doc)
        return doc


@require_db
def count(collection, filt, db=SE_DB):
    """
    Returns how many docs match a filter.
    """
    return client[db][collection].count_documents(filt)


@require_db
def delete(collection: str, filt: dict, db=SE_DB):
    """
    Find with a filter and return on the first doc found.
    """
    print(f'{filt=}')
    del_result = client[db][collection].delete_one(filt)
    return del_result.deleted_count


@require_db
def delete_many(collection: str, filt: dict, db=SE_DB):
    """
    Delete every doc that matches a filter. Returns how many did.
    """
    return client[db][collection].delete_many(filt).deleted_count


@require_db
def drop(collection, db=SE_DB):
    """
    Delete collection and everything in it, including its indexes.
    """
    client[db][collection].drop()


@require_db
@check_storable
def update(collection, filters, update_dict, db=SE_DB):
    return client[db][collection].update_one(filters, {'$set': update_dict})


@require_db
def read(collection, db=SE_DB, no_id=True, filt=None) -> list:
    """
    Returns a list from the db: every doc, or only those matching filt.
    """
    return [_set_id(doc, no_id)
            for doc in client[db][collection].find(filt or {})]


def _set_id(doc, no_id):
    """Drop doc's _id, or make it a string."""
    if no_id:
        del doc[MONGO_ID]
    else:
        convert_mongo_id(doc)
    return doc


@require_db
def read_distinct(collection, field, db=SE_DB) -> list:
    """
    Returns each different value that field has in a collection, once.
    """
    return client[db][collection].distinct(field)


def read_within(collection, point, radius_km, db=SE_DB, no_id=True,
                filt=None) -> list:
    """
    Returns the docs matching filt whose location is within radius_km of
    point (a GeoJSON point), nearest first. The collection needs
    create_geo_index().
    """
    near = {NEAR: {GEOMETRY: point, MAX_DISTANCE: km_to_meters(radius_km)}}
    return read(collection, db=db, no_id=no_id,
                filt={**(filt or {}), LOCATION: near})


@require_db
def read_nearest(collection, point, db=SE_DB, no_id=True, filt=None):
    """
    Returns the doc nearest point (a GeoJSON point) of those matching filt,
    or None if none matches. The collection needs create_geo_index().
    """
    near = {**(filt or {}), LOCATION: {NEAR: {GEOMETRY: point}}}
    for doc in client[db][collection].find(near).limit(1):
        return _set_id(doc, no_id)
    return None


@require_db
def create_geo_index(collection, db=SE_DB):
    """
    Add the 2dsphere index on location that geo queries need.
    """
    client[db][collection].create_index([(LOCATION, pm.GEOSPHERE)])


@require_db
def load_docs(collection, docs, filt=None, db=SE_DB, index=None):
    """
    Make the docs in a collection that match filt the same as docs, writing
    only what differs, and make sure it has its create_geo_index(), and an
    index on the field index, if one is given, for lookups by it. A doc
    that's already stored keeps its _id. What's new is written before what's
    gone is deleted, so whoever reads meanwhile never misses one that stays.
    If this breaks off, doing it again puts it right.
    Returns how many were written and deleted. Raises ValueError, before it
    changes anything, if there are no docs, since a source file must be
    missing then, or if two bring the same _id.
    """
    if not docs:
        raise ValueError(f'{NO_DOCS} {collection}')
    by_id = MONGO_ID in docs[0]  # otherwise MongoDB makes the ids
    if by_id and len({doc[MONGO_ID] for doc in docs}) < len(docs):
        raise ValueError(f'{SAME_ID} {collection}')
    create_geo_index(collection, db=db)
    if index:
        client[db][collection].create_index(index)
    to_write = defaultdict(list)  # several docs can be the same
    for doc in docs:
        to_write[_contents(doc, by_id)].append(doc)
    gone = []
    for doc in client[db][collection].find(filt or {}):
        same = to_write[_contents(doc, by_id)]
        if same:
            same.pop()
        else:
            gone.append(doc[MONGO_ID])
    new = [doc for same in to_write.values() for doc in same]
    if new:
        client[db][collection].bulk_write([
            pm.ReplaceOne({MONGO_ID: doc[MONGO_ID]}, doc, upsert=True)
            if by_id else pm.InsertOne(doc) for doc in new])
    if by_id:
        gone = list(set(gone) - {doc[MONGO_ID] for doc in new})
    if gone:
        client[db][collection].delete_many({MONGO_ID: {'$in': gone}})
    print(f'{collection}: {len(docs)} in the source files, '
          f'{len(new)} written, {len(gone)} deleted.')
    return len(new), len(gone)


def _contents(doc, with_id):
    """A doc as text, to compare it with another."""
    return json.dumps({field: value for field, value in doc.items()
                       if with_id or field != MONGO_ID},
                      sort_keys=True, default=str)


def read_dict(collection, key, db=SE_DB, no_id=True) -> dict:
    recs = read(collection, db=db, no_id=no_id)
    recs_as_dict = {}
    for rec in recs:
        recs_as_dict[rec[key]] = rec
    return recs_as_dict


@require_db
def fetch_all_as_dict(key, collection, db=SE_DB):
    ret = {}
    for doc in client[db][collection].find():
        del doc[MONGO_ID]
        ret[doc[key]] = doc
    return ret
