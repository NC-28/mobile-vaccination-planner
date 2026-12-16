"""
What the collections of things that people add have in common: each item has
its owner, the username of whoever added it, and an account can only have so
many. What `make load_data` loads has no owner.
"""
import data.db_connect as dbc
from security.security import OWNER

AT_THE_LIMIT = 'You already have as many as an account can have'


def owned_by(owner):
    """
    A filter for the items of one person. For None, it's for the items that
    nobody owns, since in MongoDB None matches a field that isn't there.
    """
    return {OWNER: owner}


def seen_by(owner):
    """
    A filter for the sites someone sees: what's loaded and, unless they are a
    visitor (None), their own.
    """
    return {OWNER: {'$in': [None, owner]}}


def add(collection, doc, owner, limit, db=dbc.SE_DB):
    """
    Store a doc as its owner's, and return its id. Raises ValueError if they
    have limit of them already. Without an owner, there's no limit.
    """
    if owner is None:
        return str(dbc.create(collection, dict(doc), db=db).inserted_id)
    doc_id = dbc.create(collection, {**doc, OWNER: owner}, db=db).inserted_id
    # Counted once it's stored, so that many at the same moment can't all be
    # the last one. At worst, they're all refused.
    if dbc.count(collection, owned_by(owner), db=db) > limit:
        dbc.delete(collection, {dbc.MONGO_ID: doc_id}, db=db)
        raise ValueError(f'{AT_THE_LIMIT}: {limit}. Delete one first')
    return str(doc_id)
