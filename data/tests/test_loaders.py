"""
Tests for what the five loaders have in common: each makes its collection the
same as its source files, and writes only what differs. The site loaders load
the states of TEST_STATES, never every state.
"""
from collections import Counter
from functools import partial

import pytest

import areas.load as areas_load
import areas.query as areas_qry
import candidate_sites.load as candidates_load
import candidate_sites.query as candidates_qry
import counties.load as counties_load
import counties.query as counties_qry
import data.db_connect as dbc
import states.load as states_load
import states.query as states_qry
import vaccination_sites.load as sites_load
import vaccination_sites.query as sites_qry

NAME = 'name'
FEW = areas_load.TEST_STATES
IXSCAN = 'IXSCAN'  # MongoDB's step that reads an index
# collection -> its loader, and what reads its source files
LOADERS = {
    states_qry.STATES_COLLECTION: (
        states_load.load_states, states_load.read_states),
    counties_qry.COUNTIES_COLLECTION: (
        counties_load.load_counties, counties_load.read_counties),
    areas_qry.AREAS_COLLECTION: (
        areas_load.load_areas, areas_load.read_areas),
    sites_qry.SITES_COLLECTION: (
        partial(sites_load.load_sites, codes=FEW),
        lambda: sites_load.read_sites(codes=FEW)[0]),
    candidates_qry.CANDIDATES_COLLECTION: (
        partial(candidates_load.load_candidates, codes=FEW),
        lambda: candidates_load.read_candidates(FEW)[0]),
}
# collection -> the field of its county, which most lookups go by
BY_COUNTY = {
    areas_qry.AREAS_COLLECTION: areas_qry.COUNTY_FIPS,
    sites_qry.SITES_COLLECTION: sites_qry.COUNTY_FIPS,
    candidates_qry.CANDIDATES_COLLECTION: candidates_qry.COUNTY_FIPS,
}


def stored(collection):
    return dbc.read(collection, db=dbc.TEST_DB, no_id=False)


def contents(docs):
    """How many docs there are with the same fields, whatever their ids."""
    return Counter(
        str(sorted((field, value) for field, value in doc.items()
                   if field != dbc.MONGO_ID)) for doc in docs)


@pytest.fixture(params=LOADERS)
def collection(request):
    LOADERS[request.param][0](db=dbc.TEST_DB)
    yield request.param
    dbc.drop(request.param, db=dbc.TEST_DB)


def test_loading_again_changes_nothing(collection):
    """The ids stay too, which results and opening hours go by."""
    load, read_files = LOADERS[collection]
    before = stored(collection)
    assert contents(before) == contents(read_files())
    load(db=dbc.TEST_DB)
    assert stored(collection) == before


def test_loading_puts_right_what_differs(collection):
    """
    One is missing, one has changed, and one isn't in the files, though it's
    like a stored one, in its state.
    """
    load, read_files = LOADERS[collection]
    before = stored(collection)
    missing, changed, *same = before
    found = dbc.get_collection(collection, db=dbc.TEST_DB)
    found.delete_one({NAME: missing[NAME]})
    found.update_one({NAME: changed[NAME]}, {'$set': {NAME: 'Changed'}})
    found.insert_one({**{field: value for field, value in changed.items()
                         if field != dbc.MONGO_ID},
                      NAME: 'Not in the files'})
    touched = {missing[NAME], changed[NAME]}
    load(db=dbc.TEST_DB)
    after = stored(collection)
    assert contents(after) == contents(read_files())
    kept = {doc[dbc.MONGO_ID] for doc in after}
    assert kept >= {doc[dbc.MONGO_ID] for doc in same
                    if doc[NAME] not in touched}


def test_without_any_file_nothing_changes(monkeypatch):
    """The areas have a file for each state, and all of them are gone."""
    load, _ = LOADERS[areas_qry.AREAS_COLLECTION]
    load(db=dbc.TEST_DB)
    before = stored(areas_qry.AREAS_COLLECTION)
    none = areas_load.read_areas([])
    monkeypatch.setattr(areas_load, 'read_areas', lambda: none)
    with pytest.raises(ValueError, match=dbc.NO_DOCS):
        load(db=dbc.TEST_DB)
    after = stored(areas_qry.AREAS_COLLECTION)
    dbc.drop(areas_qry.AREAS_COLLECTION, db=dbc.TEST_DB)
    assert after == before


@pytest.mark.parametrize('collection', BY_COUNTY, indirect=True)
def test_a_lookup_by_county_reads_its_index(collection):
    """Not the whole collection, which holds the country."""
    field = BY_COUNTY[collection]
    county = stored(collection)[0][field]
    plan = dbc.get_collection(collection, db=dbc.TEST_DB).find(
        {field: county}).explain()
    assert IXSCAN in str(plan['queryPlanner']['winningPlan'])
