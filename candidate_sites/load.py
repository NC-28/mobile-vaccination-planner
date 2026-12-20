#!/usr/bin/env python3
"""
Load candidate sites into the candidate_sites collection.

The places of the 50 states and DC that could host a clinic: public schools
and colleges from NCES, libraries from IMLS, city and town halls from USGS,
and community centres from OpenStreetMap. raw_data/ holds the files kept as
downloaded, built_data/ those that candidate_sites/build.py makes, and
README.md says where each one came from. The rules are in
plans/usa_data/candidate_sites.md.

A site's county is the one its source names, if the 2020 Census has it and
one of its areas is within MAX_KM_FROM_COUNTY of the place. Otherwise, and
always in Connecticut, it's the county of the nearest area of the state that
its source names. A place whose source names a county of another state is
refused.
Places that can't be used are skipped and counted by reason. The sites that
people added stay as they are.

Run from the repo root: python -m candidate_sites.load
"""
import collections
import csv
import json
import os
import re

import areas.load as areas_load
import areas.query as areas_qry
import candidate_sites.build as build
import candidate_sites.query as qry
import counties.query as counties_qry
import data.db_connect as dbc
import states.query as states_qry
from counties.load import read_counties
from counties.query import MAX_KM_FROM_COUNTY
from geo.distance import latitude, nearest, within_km
from geo.points import make_point
from security.owners import owned_by
from states.load import read_covered_states

# The service's answers, 2,000 places each, by name: a missing one is an
# error, since the load would delete its sites otherwise
TOWN_HALLS = os.path.join(build.RAW_DATA, 'usgs_townhalls_{}.geojson')
TOWN_HALL_PAGES = 11

YES = '1'  # in the colleges' directory
OFFICE = '0'  # the SECTOR of an office that isn't a college
MAIN_ID = 6  # the digits of a college's ID that a branch shares

# USGS fields, which the service returns in lowercase
USGS_NAME = 'name'
USGS_STREET = 'address'
USGS_CITY = 'city'
USGS_STATE = 'state'
USGS_ZIP = 'zipcode'

# The libraries that count: main ones and branches, not closed for now
LIBRARY_KINDS = ('CE', 'BR')
CLOSED_FOR_NOW = '23'
TRACT_COUNTY = 5  # the digits of a tract code that are its county's

# Connecticut's sources name planning regions, which the 2020 Census lacks
CONNECTICUT = 'CT'

# Why a place is skipped
OUTSIDE = 'outside the 50 states and DC'
NO_NAME = 'no name'
ONLINE = 'an online school'
DETENTION = 'a school in a detention center'
NO_DEGREES = 'a college without degrees, only an office, or closed'
BRANCH_OF_NO_DEGREES = 'a branch of a college without degrees'
NO_DIRECTORY = 'a college in no directory yet'
PRISON = 'a college program in a prison'
NOT_A_LIBRARY = 'a bookmobile or books by mail'
CLOSED = 'a library closed for now'
OTHER_STATE = 'in another state than its source names'
DETENTION_WORDS = re.compile(
    r'detention|juvenile|correction|prison|jail|JJAEP', re.I)
PRISON_WORDS = re.compile(r'correction|prison', re.I)

# One place from a file. state is the code its source names, county the FIPS
# code of the county it names, or None.
Building = collections.namedtuple(
    'Building', ['site_type', 'name', 'address', 'state', 'county',
                 'location'])


def read_buildings(codes):
    """
    Return (buildings, skipped): a Building for each place of the states
    with these codes that may host a clinic, and a (reason, place) pair for
    each place of theirs left out, and each outside the 50 states and DC.
    """
    covered = {state[states_qry.CODE] for state in read_covered_states()}
    buildings, skipped = [], []
    for site_type, places in ((qry.SCHOOL, _schools()),
                              (qry.COLLEGE, _colleges()),
                              (qry.LIBRARY, _libraries()),
                              (qry.TOWN_HALL, _town_halls()),
                              (qry.COMMUNITY_CENTER, _community_centres())):
        for building, reason in places:
            building = building._replace(site_type=site_type)
            if building.state not in covered:
                skipped.append((OUTSIDE, building))
            elif building.state not in codes:
                continue
            elif reason or not building.name:
                skipped.append((reason or NO_NAME, building))
            else:
                buildings.append(building)
    return buildings, skipped


def _nces_building(row):
    return Building(
        None, row[build.NCES_NAME],
        _address(row[build.NCES_STREET], row[build.NCES_CITY],
                 row[build.NCES_STATE], row[build.NCES_ZIP]),
        row[build.NCES_STATE], row[build.NCES_COUNTY],
        make_point(row[build.NCES_LAT], row[build.NCES_LON]))


def school_reason(row, online):
    """
    Why a row of the schools' file is left out, or None. online are the IDs
    of the schools that are online only.
    """
    if row[build.SCHOOL_ID] in online:
        return ONLINE
    if DETENTION_WORDS.search(row[build.NCES_NAME]):
        return DETENTION
    return None


def college_reason(row, directory):
    """
    Why a row of the colleges' file is left out, or None. directory has the
    rows of the colleges' directory, by ID. A branch isn't in it: its ID is
    longer, and starts with its main college's.
    """
    def gives_degrees(college):
        return (college[build.DEGREES] == YES and college[build.ACTIVE] == YES
                and college[build.SECTOR] != OFFICE)

    unit = row[build.COLLEGE_ID]
    main = directory.get(unit[:MAIN_ID])
    if unit in directory:
        reason = None if gives_degrees(directory[unit]) else NO_DEGREES
    elif main:
        reason = None if gives_degrees(main) else BRANCH_OF_NO_DEGREES
    else:
        reason = NO_DIRECTORY
    return reason or (
        PRISON if PRISON_WORDS.search(row[build.NCES_NAME]) else None)


def library_reason(row):
    """Why a row of the libraries' file is left out, or None."""
    if row[build.OUTLET_TYPE] not in LIBRARY_KINDS:
        return NOT_A_LIBRARY
    if row[build.STATUS] == CLOSED_FOR_NOW:
        return CLOSED
    return None


def _schools():
    """(Building, why it's left out or None) for each school."""
    online = {row[build.SCHOOL_ID] for row in _rows(build.ONLINE_SCHOOLS)}
    for row in build.school_rows():
        yield _nces_building(row), school_reason(row, online)


def _colleges():
    """(Building, why it's left out or None) for each college."""
    directory = {row[build.COLLEGE_ID]: row
                 for row in _rows(build.COLLEGE_TYPES)}
    for row in build.nces_rows(build.COLLEGES, build.COLLEGE_COLUMNS):
        yield _nces_building(row), college_reason(row, directory)


def _libraries():
    """(Building, why it's left out or None) for each library outlet."""
    for row in _rows(build.LIBRARIES):
        library = Building(
            None, row[build.LIBRARY_NAME],
            _address(row[build.STREET], row[build.CITY], row[build.STATE],
                     row[build.ZIP]),
            row[build.STATE], row[build.TRACT][:TRACT_COUNTY],
            make_point(row[build.LATITUDE], row[build.LONGITUDE]))
        yield library, library_reason(row)


def _rows(path):
    """The rows of a built CSV file."""
    with open(path, newline='', encoding=build.ENCODING) as built:
        return list(csv.DictReader(built))


def _town_halls():
    """(Building, None) for each town hall, in all the service's answers."""
    for page in range(1, TOWN_HALL_PAGES + 1):
        for props, location in _features(TOWN_HALLS.format(page)):
            yield Building(
                None, props[USGS_NAME],
                _address(props[USGS_STREET], props[USGS_CITY],
                         props[USGS_STATE], props[USGS_ZIP]),
                props[USGS_STATE], None, location), None


def _community_centres():
    """(Building, None) for each community centre."""
    for props, location in _features(build.COMMUNITY_CENTRES):
        tags = props[build.TAGS]
        street = ' '.join(filter(None, [tags.get(build.HOUSE_NUMBER_TAG),
                                        tags.get(build.STREET_TAG)]))
        yield Building(
            None, tags.get(build.NAME_TAG),
            _address(street, tags.get(build.CITY_TAG),
                     tags.get(build.STATE_TAG), tags.get(build.ZIP_TAG)),
            props[build.FOUND_IN], None, location), None


def _features(path):
    """Yield (properties, location) for each feature in a GeoJSON file."""
    with open(path, encoding=build.ENCODING) as file:
        for feature in json.load(file)[build.FEATURES]:
            lon, lat = feature[build.GEOMETRY][build.COORDINATES]
            yield feature[build.PROPERTIES], make_point(lat, lon)


def _address(street, city, state, zip_code):
    """'street, city, state zip', leaving out any part the source lacks."""
    region = ' '.join(filter(None, [state, zip_code]))
    return ', '.join(filter(None, [street, city, region]))


def read_candidates(codes=None):
    """
    Return (sites, skipped): a document for each usable place of the states
    with these codes, by default the 50 states and DC, and a (reason, place)
    pair for each skipped one.
    """
    states = {state[states_qry.CODE]: state[states_qry.FIPS]
              for state in read_covered_states()}
    codes = set(states if codes is None else codes)
    counties = {county[counties_qry.FIPS]: county
                for county in read_counties()}
    state_areas, county_points = {}, {}
    for code in codes:
        areas = sorted(areas_load.read_areas([areas_load.tract_file(code)]),
                       key=lambda area: latitude(area[dbc.LOCATION]))
        state_areas[code] = areas, [area[dbc.LOCATION] for area in areas]
        county_points.update(areas_load.points_by_county(areas))

    buildings, skipped = read_buildings(codes)
    sites = []
    for building in buildings:
        named = counties.get(building.county)
        if named and named[counties_qry.STATE_FIPS] != states[building.state]:
            skipped.append((OTHER_STATE, building))
            continue
        fips = county_of(building, counties, *state_areas[building.state],
                         county_points)
        county = counties[fips]
        sites.append({
            qry.NAME: building.name,
            qry.ADDRESS: building.address,
            qry.SITE_TYPE: building.site_type,
            qry.STATE_FIPS: county[counties_qry.STATE_FIPS],
            qry.COUNTY_FIPS: fips,
            dbc.LOCATION: building.location,
            qry.CAPACITY: qry.DEFAULT_CAPACITY,
        })
    return sites, skipped


def county_of(building, counties, areas, area_points, county_points):
    """
    The FIPS code of a building's county: the one its source names, if it's
    in counties, by FIPS, and one of its county_points is within
    MAX_KM_FROM_COUNTY. Otherwise, and always in Connecticut, the county of
    the nearest of areas, those of the building's state, whose points
    area_points are, sorted by latitude.
    """
    fips = building.county
    if (building.state != CONNECTICUT and fips in counties
            and within_km(building.location, county_points[fips],
                          MAX_KM_FROM_COUNTY)):
        return fips
    return areas[nearest(building.location, area_points)][
        areas_qry.COUNTY_FIPS]


def load_candidates(db=dbc.SE_DB, codes=None):
    """
    Make the sites in the candidate_sites collection that nobody owns the
    same as the usable places of the states with these codes, by default
    the 50 states and DC. With codes, other states' sites stay as they are.
    Returns the skipped (reason, place) pairs.
    """
    sites, skipped = read_candidates(codes)
    loaded = {**owned_by(None)}
    if codes is not None:
        states = {state[states_qry.CODE]: state[states_qry.FIPS]
                  for state in read_covered_states()}
        loaded[qry.STATE_FIPS] = {'$in': [states[code] for code in codes]}
    dbc.load_docs(qry.CANDIDATES_COLLECTION, sites, loaded, db=db)
    return skipped


def main():
    skipped = load_candidates()
    for reason, n in collections.Counter(r for r, _ in skipped).items():
        print(f'Skipped {n}: {reason}')
    for reason, place in skipped:
        if reason == OTHER_STATE:
            print(f'  {place.name}, {place.address}')


if __name__ == '__main__':
    main()
