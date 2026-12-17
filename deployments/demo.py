#!/usr/bin/env python3
"""
Saves the sample that shows what the app does, one account's mobile units and
campaigns with their results and scenarios, and gives it to another account.

The file goes into the repo, which is public. So it has nothing about the
account, neither its username nor a login, and no plan that uses a site which
only that account sees.

In another database, the loaded sites have other ids than in the saved results.
Those still say where to go, since they have each site's name, address and
location. Optimizing the campaign again gives it the ids there.

Run from the repo root, with the account's username:
    make save_demo OWNER=<username>
    make load_demo OWNER=<username>
"""
import argparse
import json
import os
import sys

import campaigns.query as campaigns_qry
import candidate_sites.query as candidates_qry
import data.db_connect as dbc
import deployments.query as qry
import mobile_units.query as units_qry
from access.optimizer import SELECTED_SITES, SITE_ID
from security.accounts import ACCOUNTS_COLLECTION
from security.owners import AT_THE_LIMIT, owned_by
from security.security import OWNER

DEMO_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'bkup',
                         'demo.json')
ENCODING = 'utf-8'
SAVE, LOAD = 'save', 'load'

# In the order they're stored, so a campaign never names something missing
COLLECTIONS = (units_qry.UNITS_COLLECTION, qry.DEPLOYMENTS_COLLECTION,
               campaigns_qry.CAMPAIGNS_COLLECTION)
# How many an account can have of those that have an owner
LIMITS = {units_qry.UNITS_COLLECTION: units_qry.MAX_UNITS,
          campaigns_qry.CAMPAIGNS_COLLECTION: campaigns_qry.MAX_CAMPAIGNS}

# Why nothing is saved or loaded
NO_CAMPAIGNS = 'has no campaigns, so there is nothing to save'
OWN_SITES = ('The file would be public, but a plan uses sites that are not '
             'among the loaded ones')
NO_ACCOUNT = 'has no account here, so sign up first'
LOADED_ALREADY = ('The sample is here already, in another account or changed '
                  'since')


def save(username, file_path=DEMO_FILE, db=dbc.SE_DB):
    """
    Save an account's units, campaigns, results and scenarios. Returns how
    many of each. Raises ValueError, and saves nothing, if it has no campaigns
    or one of the plans uses a site that isn't public.
    """
    username = username.lower()
    campaigns = campaigns_qry.get_campaigns(username, db=db)
    if not campaigns:
        raise ValueError(f'{username} {NO_CAMPAIGNS}')
    deployments = []
    for campaign in campaigns:
        results = qry.get_deployment(campaign[campaigns_qry.DEPLOYMENT_ID],
                                     db=db)
        deployments += [results] if results else []
        deployments += qry.get_scenarios(campaign[campaigns_qry.ID], db=db)
    _check_sites(deployments, db)
    found = {
        units_qry.UNITS_COLLECTION: units_qry.get_units(username, db=db),
        qry.DEPLOYMENTS_COLLECTION: deployments,
        campaigns_qry.CAMPAIGNS_COLLECTION: campaigns}
    sample = {collection: [
        {field: value for field, value in doc.items() if field != OWNER}
        for doc in docs] for collection, docs in found.items()}
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, 'w', encoding=ENCODING, newline='\n') as demo_file:
        json.dump(sample, demo_file, ensure_ascii=False, indent=2)
        demo_file.write('\n')
    return _count(sample)


def load(username, file_path=DEMO_FILE, db=dbc.SE_DB):
    """
    Give the saved units, campaigns, results and scenarios to an account,
    with the ids they had, since they name each other. What it has already is
    left as it is, so a load that broke off can be done again. Returns how
    many of each the sample has. Raises ValueError, and stores nothing, if
    there's no such account, it would have too many, or any of them is there
    but isn't the same.
    """
    username = username.lower()
    with open(file_path, encoding=ENCODING) as demo_file:
        sample = json.load(demo_file)
    if not dbc.read_one(ACCOUNTS_COLLECTION, {dbc.MONGO_ID: username}, db=db):
        raise ValueError(f'{username} {NO_ACCOUNT}')
    to_store = {collection: _missing(sample[collection], collection, username,
                                     db)
                for collection in COLLECTIONS}
    for collection, docs in to_store.items():
        if docs:
            dbc.create_many(collection, docs, db=db)
    return _count(sample)


def _check_sites(deployments, db):
    """Raise ValueError if a chosen site is someone's own, or was deleted."""
    chosen = {site[SITE_ID]: site[candidates_qry.NAME]
              for deployment in deployments
              for site in deployment[SELECTED_SITES]}
    loaded = {site[candidates_qry.ID]
              for site in candidates_qry.get_sites(db=db)}
    others = [name for site_id, name in chosen.items()
              if site_id not in loaded]
    if others:
        raise ValueError(f'{OWN_SITES}: {others}')


def _missing(items, collection, username, db):
    """
    The items that aren't stored yet, as they're stored for an account.
    Raises ValueError if one is there but isn't the same, or there would be
    too many.
    """
    limit = LIMITS.get(collection)
    owner = {OWNER: username} if limit else {}
    docs = {item[qry.ID]: {
        **{field: value for field, value in item.items() if field != qry.ID},
        **owner, **dbc.id_filter(item[qry.ID])} for item in items}
    ids = [doc[dbc.MONGO_ID] for doc in docs.values()]
    for stored in dbc.read(collection, db=db, no_id=False,
                           filt={dbc.MONGO_ID: {'$in': ids}}):
        doc = docs.pop(stored[dbc.MONGO_ID])
        if {**doc, dbc.MONGO_ID: stored[dbc.MONGO_ID]} != stored:
            raise ValueError(LOADED_ALREADY)
    if limit and docs and len(docs) + dbc.count(
            collection, owned_by(username), db=db) > limit:
        raise ValueError(f'{AT_THE_LIMIT}: {limit} {collection}')
    return list(docs.values())


def _count(sample):
    return {collection: len(sample[collection]) for collection in COLLECTIONS}


def main(args=None):
    parser = argparse.ArgumentParser(
        description='Save the sample of an account, or give it to one.')
    parser.add_argument('action', choices=(SAVE, LOAD))
    parser.add_argument('username')
    options = parser.parse_args(args)
    action = save if options.action == SAVE else load
    try:
        print(action(options.username))
    except (ValueError, FileNotFoundError) as err:
        sys.exit(str(err))


if __name__ == '__main__':
    main()
