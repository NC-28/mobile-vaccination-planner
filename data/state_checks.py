#!/usr/bin/env python3
"""
The data checks of each state, from the files in the repo, without a
database. They have the numbers of plans/usa_data/checks.md.

Run from the repo root: python -m data.state_checks [state codes]
Without codes, it checks the 50 states and DC. It prints a row for each state,
then what's wrong, and exits with 1 if anything is.
"""
import collections
import csv
import os
import sys

import areas.load as areas_load
import areas.query as areas_qry
import candidate_sites.query as candidates_qry
import counties.query as counties_qry
import data.db_connect as dbc
import states.query as states_qry
import vaccination_sites.build as build
from candidate_sites.load import read_candidates
from counties.load import read_counties
from counties.query import MAX_KM_FROM_COUNTY
from geo.distance import within_km
from states.load import read_covered_states

AREAS_ADD_UP = '1 areas add up'
PHARMACY_COUNT = '2 pharmacies for the people'
LOCATED = '3 pharmacies with coordinates'
RIGHT_STATE = '5 pharmacies in their state'
DECIDED = '6 positions decided'
NO_CLOSED_CHAIN = '7 no closed chain'
SITES_BY_COUNTY = '9 a candidate site in every county'
SITES_NEAR = '10 candidate sites near their county'
WITHOUT_PHARMACY = '11 counties without a pharmacy'
SITES_BY_KIND = '8 candidate sites by kind'

# the legal name of the closed chain's Eckerd stores
ECKERD = 'ECKERD CORPORATION'
PER_PEOPLE = 100_000
FEWEST, MOST = 10, 27  # pharmacies for PER_PEOPLE: 11.5 to 25.3 measured
LOCATED_SHARE = 0.95
# check 9 counts these kinds, and these counties have none of them: Loving
# (TX), Kalawao (HI) and Buffalo (SD)
COUNTED_KINDS = (candidates_qry.SCHOOL, candidates_qry.COLLEGE,
                 candidates_qry.LIBRARY, candidates_qry.TOWN_HALL)
WITHOUT_SITE = ('48301', '15005', '46017')
PASSED = 'passed'
FAILED = 'FAILED'
NOT_A_STATE = 'is not one of the 50 states and DC'


def areas_add_up(areas, counties):
    """
    Check 1: the people in each county's areas add up to the county's
    population. areas and counties, by FIPS, are those of one state.
    Returns what's wrong, a sentence each.
    """
    people = collections.Counter()
    for area in areas:
        people[area[areas_qry.COUNTY_FIPS]] += area[areas_qry.POPULATION]
    wrong = [f'{fips} has {people[fips]} people in its areas and '
             f'{county[counties_qry.POPULATION]} in the county file'
             for fips, county in counties.items()
             if people[fips] != county[counties_qry.POPULATION]]
    return wrong + [f'{fips} has areas but is not a county of the state'
                    for fips in people if fips not in counties]


def pharmacy_checks(pharmacies, state_fips, people):
    """
    Checks 2, 3, 5, 6 and 7 of a state's pharmacies, the rows of the pharmacy
    file, with the state's FIPS and its people. Returns {check: what's
    wrong}.
    """
    per_people = len(pharmacies) * PER_PEOPLE / people
    located = [p for p in pharmacies if p[build.LATITUDE]]
    return {
        PHARMACY_COUNT: [] if FEWEST <= per_people <= MOST else [
            f'{per_people:.1f} for {PER_PEOPLE:,} people, not {FEWEST} '
            f'to {MOST}'],
        LOCATED: [] if len(located) >= LOCATED_SHARE * len(pharmacies) else [
            f'{len(located):,} of {len(pharmacies):,}, under '
            f'{LOCATED_SHARE:.0%}'],
        RIGHT_STATE: [f'{p[build.ID]} is in county {p[build.COUNTY]}'
                      for p in located
                      if not p[build.COUNTY].startswith(state_fips)],
        DECIDED: [f'{p[build.ID]} is unsure, {p[build.APART_KM]} km apart'
                  for p in pharmacies if p[build.UNSURE]
                  and float(p[build.APART_KM]) > build.DECIDE_KM],
        NO_CLOSED_CHAIN: [f'{p[build.ID]} {p[build.NAME]}' for p in pharmacies
                          if p[build.NAME].upper().startswith(
                              build.CLOSED_CHAIN)
                          or p[build.NAME].upper().startswith(ECKERD)],
    }


def candidate_checks(sites, counties, areas):
    """
    Checks 9 and 10 of a state's candidate sites, with its counties, by
    FIPS, and its areas. Returns {check: what's wrong}.
    """
    with_site = {site[candidates_qry.COUNTY_FIPS] for site in sites
                 if site[candidates_qry.SITE_TYPE] in COUNTED_KINDS}
    county_points = collections.defaultdict(list)
    for area in areas:
        county_points[area[areas_qry.COUNTY_FIPS]].append(area[dbc.LOCATION])
    return {
        SITES_BY_COUNTY: [
            f'{fips} {county[counties_qry.NAME]} has none'
            for fips, county in sorted(counties.items())
            if fips not in with_site and fips not in WITHOUT_SITE],
        SITES_NEAR: [
            f'{site[candidates_qry.NAME]}, {site[candidates_qry.ADDRESS]}, '
            f'is over {MAX_KM_FROM_COUNTY} km from every area of '
            f'{site[candidates_qry.COUNTY_FIPS]}'
            for site in sites
            if not within_km(site[dbc.LOCATION],
                             county_points[site[candidates_qry.COUNTY_FIPS]],
                             MAX_KM_FROM_COUNTY)],
    }


def read_pharmacies():
    """The rows of the pharmacy file, by the state of their address."""
    by_state = collections.defaultdict(list)
    with open(build.BUILT_FILE, newline='', encoding='utf-8') as built:
        for row in csv.DictReader(built):
            by_state[row[build.STATE_CODE]].append(row)
    return by_state


def check_state(code, state_fips, counties, pharmacies, sites):
    """
    Return ({check: what's wrong}, areas, counties without a pharmacy) for
    the state with this code and FIPS, whose counties these are, by FIPS,
    and whose pharmacies and candidate sites these are.
    """
    path = areas_load.tract_file(code)
    areas = areas_load.read_areas([path]) if os.path.isfile(path) else []
    results = {AREAS_ADD_UP: areas_add_up(areas, counties) if areas else [
        f'{areas_load.NO_FILE} {code}']}
    results.update(pharmacy_checks(pharmacies, state_fips, sum(
        county[counties_qry.POPULATION] for county in counties.values())))
    results.update(candidate_checks(sites, counties, areas))
    served = {p[build.COUNTY] for p in pharmacies}
    return results, areas, [f'{fips} {county[counties_qry.NAME]}'
                            for fips, county in sorted(counties.items())
                            if fips not in served]


def main(codes):
    """Check these states, or all of them, print it, and return 0 or 1."""
    states = {state[states_qry.CODE]: state
              for state in read_covered_states()}
    unknown = [code for code in codes if code not in states]
    if unknown:
        print(f'{", ".join(unknown)} {NOT_A_STATE}')
        return 1
    counties = collections.defaultdict(dict)  # state FIPS -> FIPS -> county
    for county in read_counties():
        counties[county[counties_qry.STATE_FIPS]][
            county[counties_qry.FIPS]] = county
    pharmacies = read_pharmacies()
    codes = codes or sorted(states)
    sites = collections.defaultdict(list)  # state FIPS -> its sites
    for site in read_candidates([
            code for code in codes
            if os.path.isfile(areas_load.tract_file(code))])[0]:
        sites[site[candidates_qry.STATE_FIPS]].append(site)
    wrong, notes, area_count, people = [], [], 0, 0
    for code in codes:
        fips = states[code][states_qry.FIPS]
        results, areas, without = check_state(code, fips, counties[fips],
                                              pharmacies[code], sites[fips])
        print(f'{code:<4}' + '  '.join(
            f'{check}: {FAILED if found else PASSED}'
            for check, found in results.items()))
        kinds = collections.Counter(site[candidates_qry.SITE_TYPE]
                                    for site in sites[fips])
        print(f'    {SITES_BY_KIND}: ' + ', '.join(
            f'{kind} {kinds[kind]:,}' for kind in candidates_qry.SITE_TYPES))
        wrong += [f'{code} {check}: {sentence}'
                  for check, found in results.items() for sentence in found]
        if without:
            notes.append(f'{code} {WITHOUT_PHARMACY}: {", ".join(without)}')
        area_count += len(areas)
        people += sum(area[areas_qry.POPULATION] for area in areas)
    print(f'In all: {len(codes)} states, {area_count:,} areas, '
          f'{people:,} people, '
          f'{sum(len(pharmacies[code]) for code in codes):,} pharmacies')
    for sentence in wrong + notes:
        print(sentence)
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
