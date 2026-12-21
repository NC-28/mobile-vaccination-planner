#!/usr/bin/env python3
"""
Build the files of candidate_sites/built_data from their sources on the web:
the libraries, the community centres of every state, the online schools and
the kinds of colleges. Each keeps only the columns that sources.md names,
since the sources also hold phone numbers, email addresses and people's
names.

The sources are in plans/usa_data/sources.md, the rules in
plans/usa_data/candidate_sites.md. Standard library only.

Run from the repo root: python -m candidate_sites.build --cache <folder>
What it read stays in the cache folder: each zip, each page of the online
schools, and each state's community centres. It stops by itself after
TIME_LIMIT seconds, and run again, it goes on with what it hasn't read. A
state that Overpass doesn't answer on either server goes without community
centres. For a refresh, delete the cache.
"""
import csv
import io
import json
import os
import re
import sys
import urllib.parse
import zipfile

import states.query as states_qry
import vaccination_sites.build as pharmacy_build
from states.load import read_covered_states

RAW_DATA = os.path.join(os.path.dirname(__file__), 'raw_data')
BUILT_DATA = os.path.join(os.path.dirname(__file__), 'built_data')
LIBRARIES = os.path.join(BUILT_DATA, 'imls_libraries.csv')
COMMUNITY_CENTRES = os.path.join(BUILT_DATA, 'osm_community_centres.geojson')
ONLINE_SCHOOLS = os.path.join(BUILT_DATA, 'nces_online_schools.csv')
COLLEGE_TYPES = os.path.join(BUILT_DATA, 'nces_college_types.csv')
ENCODING = pharmacy_build.ENCODING  # of the built files and cached answers

# The library survey's outlet file, one row for each library building
LIBRARY_SURVEY = ('https://www.imls.gov/sites/default/files/2026-06/'
                  'pls_fy2024_csv.zip')
OUTLETS = 'pls_fy24_outlet_pud24i.csv'
OUTLETS_ENCODING = 'cp1252'  # Windows': its dashes aren't Latin-1's
STATE = 'STABR'
LIBRARY_NAME = 'LIBNAME'
STREET = 'ADDRESS'
CITY = 'CITY'
ZIP = 'ZIP'
OUTLET_TYPE = 'C_OUT_TY'
STATUS = 'STATSTRU'
LONGITUDE = 'LONGITUD'
LATITUDE = 'LATITUDE'
TRACT = 'CENTRACT'
LIBRARY_COLUMNS = (STATE, 'FSCSKEY', 'FSCS_SEQ', LIBRARY_NAME, STREET, CITY,
                   ZIP, OUTLET_TYPE, STATUS, LONGITUDE, LATITUDE, TRACT)

# OpenStreetMap's community centres, a state at a time
COMMUNITY_CENTRE = 'community_centre'  # the amenity
NAME_TAG = 'name'
HOUSE_NUMBER_TAG = 'addr:housenumber'
STREET_TAG = 'addr:street'
CITY_TAG = 'addr:city'
STATE_TAG = 'addr:state'
ZIP_TAG = 'addr:postcode'
KEPT_TAGS = (NAME_TAG, HOUSE_NUMBER_TAG, STREET_TAG, CITY_TAG, STATE_TAG,
             ZIP_TAG)  # the others hold phone numbers and email addresses
# GeoJSON, and the properties of a community centre
FEATURES = 'features'
GEOMETRY = 'geometry'
COORDINATES = 'coordinates'
PROPERTIES = 'properties'
OSM_TYPE = 'osm_type'
OSM_ID = 'osm_id'
FOUND_IN = 'state'  # the code of the state whose answer it came in
TAGS = 'tags'
# a place in Overpass's answer
ELEMENT_TYPE = 'type'
ELEMENT_ID = 'id'
ELEMENT_TAGS = 'tags'

# NCES's files of schools and colleges, kept as downloaded: separated by |,
# without a header row, with these columns first
SCHOOLS = os.path.join(RAW_DATA, 'nces_public_schools.txt')
COLLEGES = os.path.join(RAW_DATA, 'nces_colleges.txt')
NCES_ENCODING = 'utf-8'
NCES_DELIMITER = '|'
SCHOOL_ID = 'NCESSCH'
COLLEGE_ID = 'UNITID'
NCES_NAME = 'NAME'
NCES_STREET = 'STREET'
NCES_CITY = 'CITY'
NCES_STATE = 'STATE'
NCES_ZIP = 'ZIP'
NCES_COUNTY = 'CNTY'
NCES_LAT = 'LAT'
NCES_LON = 'LON'
NCES_PLACE = (NCES_STREET, NCES_CITY, NCES_STATE, NCES_ZIP, 'STFIP',
              NCES_COUNTY, 'NMCNTY', 'LOCALE', NCES_LAT, NCES_LON)
SCHOOL_COLUMNS = (SCHOOL_ID, 'LEAID', NCES_NAME, 'OPSTFIPS') + NCES_PLACE
COLLEGE_COLUMNS = (COLLEGE_ID, NCES_NAME) + NCES_PLACE

# The schools that are online only: those the school characteristics say
# are, and of the schools new since then, those named so
SCHOOL_CHARACTERISTICS = (
    'https://nces.ed.gov/opengis/rest/services/K12_School_Locations/'
    'EDGE_ADMINDATA_PUBLICSCH_2425/MapServer/1/query')
ONLINE_ONLY = "VIRTUAL='Full Virtual'"
ONLINE_WORDS = re.compile(r'\b(virtual|online)\b', re.I)
PAGE = 2000  # the most the service sends for a request
DOWNLOAD_SECONDS = 120  # what one request may take

# NCES's directory of colleges
COLLEGE_DIRECTORY = 'https://nces.ed.gov/ipeds/datacenter/data/HD2024.zip'
DIRECTORY_ENCODING = 'utf-8-sig'  # it starts with a byte-order mark
DEGREES = 'DEGGRANT'
SECTOR = 'SECTOR'
ACTIVE = 'CYACTIVE'
COLLEGE_TYPE_COLUMNS = (COLLEGE_ID, DEGREES, SECTOR, ACTIVE)


def build_files(cache):
    """Write the four built files, from the cache or the web."""
    libraries(cache)
    community_centres(cache)
    online_schools(cache)
    college_types(cache)


def libraries(cache):
    """Write LIBRARIES: the outlet file's LIBRARY_COLUMNS."""
    rows = _zip_rows(_downloaded(LIBRARY_SURVEY, cache), OUTLETS,
                     OUTLETS_ENCODING)
    _write_columns(LIBRARIES, LIBRARY_COLUMNS, rows)
    print(f'Libraries: {len(rows):,} rows')


def community_centres(cache):
    """
    Write COMMUNITY_CENTRES: every amenity=community_centre of every state,
    once, as a point with KEPT_TAGS and the state whose answer it came in.
    """
    features, seen, without = [], set(), []
    for state in read_covered_states():
        code = state[states_qry.CODE]
        path = os.path.join(cache, f'osm_community_centres_{code}.json')
        if not os.path.exists(path):
            answer = pharmacy_build.overpass(
                pharmacy_build.OVERPASS_QUERY.format(
                    code=code, amenity=COMMUNITY_CENTRE), f'{path}.tries')
            if answer is None:
                without.append(code)
                continue
            _save(json.dumps(answer).encode(ENCODING), path)
        with open(path, encoding=ENCODING) as cached:
            elements = json.load(cached)[pharmacy_build.OVERPASS_ELEMENTS]
        for element in elements:
            point = element.get(pharmacy_build.OVERPASS_CENTER, element)
            key = (element[ELEMENT_TYPE], element[ELEMENT_ID])
            if key in seen or pharmacy_build.OVERPASS_LAT not in point:
                continue
            seen.add(key)
            tags = element.get(ELEMENT_TAGS, {})
            features.append({
                'type': 'Feature',
                GEOMETRY: {'type': 'Point',
                           COORDINATES: [point[pharmacy_build.OVERPASS_LON],
                                         point[pharmacy_build.OVERPASS_LAT]]},
                PROPERTIES: {OSM_TYPE: element[ELEMENT_TYPE],
                             OSM_ID: element[ELEMENT_ID],
                             FOUND_IN: code,
                             TAGS: {tag: tags[tag] for tag in KEPT_TAGS
                                    if tag in tags}}})
    _save(json.dumps({'type': 'FeatureCollection', FEATURES: features},
                     separators=(',', ':')).encode(ENCODING),
          COMMUNITY_CENTRES)
    print(f'Community centres: {len(features):,}' + (
        f'; no answer from either Overpass server for {", ".join(without)}'
        if without else ''))


def nces_rows(path, columns):
    """The rows of one of NCES's files, by its columns."""
    with open(path, newline='', encoding=NCES_ENCODING) as nces_file:
        for row in csv.reader(nces_file, delimiter=NCES_DELIMITER):
            yield dict(zip(columns, row))


def school_rows():
    """The rows of SCHOOLS."""
    return nces_rows(SCHOOLS, SCHOOL_COLUMNS)


def online_schools(cache):
    """
    Write ONLINE_SCHOOLS: the SCHOOL_ID of each school online only. The
    characteristics, a year older than SCHOOLS, decide for the schools in
    them. A school that isn't in them yet is online only if its name has
    ONLINE_WORDS.
    """
    virtual = {row[SCHOOL_ID] for row in _characteristics(
        ONLINE_ONLY, os.path.join(cache, 'nces_online_schools'))}
    named = sorted({row[SCHOOL_ID] for row in school_rows()
                    if ONLINE_WORDS.search(row[NCES_NAME])} - virtual)
    listed = {row[SCHOOL_ID] for row in _characteristics(
        f"{SCHOOL_ID} IN ({','.join(repr(school) for school in named)})",
        os.path.join(cache, 'nces_named_online'))} if named else set()
    new = set(named) - listed
    pharmacy_build.write_rows(ONLINE_SCHOOLS, (SCHOOL_ID,), (
        {SCHOOL_ID: school} for school in sorted(virtual | new)))
    print(f'Online schools: {len(virtual):,} by the characteristics, and '
          f'{len(new):,} new ones by their names')


def _characteristics(where, base):
    """
    The attributes of the rows of the school characteristics that match
    where, a page at a time, each cached in a file whose name starts with
    base.
    """
    rows, offset = [], 0
    while True:
        path = f'{base}_{offset}.json'
        if not os.path.exists(path):
            form = urllib.parse.urlencode({
                'where': where, 'outFields': SCHOOL_ID,
                'returnGeometry': 'false', 'orderByFields': 'OBJECTID',
                'resultOffset': offset, 'resultRecordCount': PAGE,
                'f': 'json'}).encode()
            answer = _get(SCHOOL_CHARACTERISTICS, form)
            if FEATURES not in json.loads(answer):  # an error, kept out
                raise ValueError(f'{SCHOOL_CHARACTERISTICS}: {answer[:200]}')
            _save(answer, path)
        with open(path, encoding=ENCODING) as cached:
            page = json.load(cached)[FEATURES]
        rows += [feature['attributes'] for feature in page]
        if len(page) < PAGE:
            return rows
        offset += PAGE


def college_types(cache):
    """Write COLLEGE_TYPES: the directory's COLLEGE_TYPE_COLUMNS."""
    path = _downloaded(COLLEGE_DIRECTORY, cache)
    with zipfile.ZipFile(path) as packed:
        member, = packed.namelist()
    rows = _zip_rows(path, member, DIRECTORY_ENCODING)
    _write_columns(COLLEGE_TYPES, COLLEGE_TYPE_COLUMNS, rows)
    print(f'Colleges in the directory: {len(rows):,}')


def _get(url, form=None):
    pharmacy_build.check_time(DOWNLOAD_SECONDS)
    return pharmacy_build.ask(url, form, timeout=DOWNLOAD_SECONDS)


def _save(data, path):
    with open(f'{path}.part', 'wb') as out:
        out.write(data)
    os.replace(f'{path}.part', path)


def _downloaded(url, cache):
    """The path of url's file in the cache, downloaded if it isn't there."""
    path = os.path.join(cache, os.path.basename(url))
    if not os.path.exists(path):
        _save(_get(url), path)
    return path


def _zip_rows(path, member, encoding):
    """The rows of the CSV file member, by its base name, in a zip."""
    with zipfile.ZipFile(path) as packed:
        name, = [n for n in packed.namelist()
                 if os.path.basename(n).lower() == member.lower()]
        text = packed.read(name).decode(encoding)
    return list(csv.DictReader(io.StringIO(text, newline='')))


def _write_columns(path, columns, rows):
    """Write only these columns of the rows."""
    pharmacy_build.write_rows(path, columns, (
        {column: row[column] for column in columns} for row in rows))


def main(argv=None):
    return pharmacy_build.run(build_files, __doc__.split('\n\n')[0], argv)


if __name__ == '__main__':
    sys.exit(main())
