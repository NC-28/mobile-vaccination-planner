#!/usr/bin/env python3
"""
The data checks of each state, from the files in the repo, without a
database. They have the numbers of plans/usa_data/checks.md.

Run from the repo root: python -m data.state_checks [state codes]
Without codes, it checks the 50 states and DC. It prints a row for each state,
then what's wrong, and exits with 1 if anything is.
"""
import collections
import os
import sys

import areas.load as areas_load
import areas.query as areas_qry
import counties.query as counties_qry
import states.query as states_qry
from counties.load import read_counties
from states.load import read_states

LATER = ('PR',)  # Puerto Rico comes later, with the rest of its data

AREAS_ADD_UP = '1 areas add up'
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


def check_state(code, counties):
    """
    Return ({check: what's wrong}, areas) for the state with this code, whose
    counties these are, by FIPS.
    """
    path = areas_load.tract_file(code)
    if not os.path.isfile(path):
        return {AREAS_ADD_UP: [f'{areas_load.NO_FILE} {code}']}, []
    areas = areas_load.read_areas([path])
    return {AREAS_ADD_UP: areas_add_up(areas, counties)}, areas


def main(codes):
    """Check these states, or all of them, print it, and return 0 or 1."""
    states = {state[states_qry.CODE]: state for state in read_states()
              if state[states_qry.CODE] not in LATER}
    unknown = [code for code in codes if code not in states]
    if unknown:
        print(f'{", ".join(unknown)} {NOT_A_STATE}')
        return 1
    counties = collections.defaultdict(dict)  # state FIPS -> FIPS -> county
    for county in read_counties():
        counties[county[counties_qry.STATE_FIPS]][
            county[counties_qry.FIPS]] = county
    codes = codes or sorted(states)
    wrong, area_count, people = [], 0, 0
    for code in codes:
        results, areas = check_state(
            code, counties[states[code][states_qry.FIPS]])
        print(f'{code:<4}' + '  '.join(
            f'{check}: {FAILED if found else PASSED}'
            for check, found in results.items()))
        wrong += [f'{code} {check}: {sentence}'
                  for check, found in results.items() for sentence in found]
        area_count += len(areas)
        people += sum(area[areas_qry.POPULATION] for area in areas)
    print(f'In all: {len(codes)} states, {area_count:,} areas, '
          f'{people:,} people')
    for sentence in wrong:
        print(sentence)
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
