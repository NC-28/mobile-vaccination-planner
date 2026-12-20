#!/usr/bin/env python3
"""
Build the files of candidate_sites/built_data from their sources on the web:
the libraries, the community centres of every state, the online schools and
the kinds of colleges. Each keeps only what the loader reads, since the
sources also hold phone numbers, email addresses and people's names.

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
import urllib.request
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
ENCODING = 'utf-8'  # of the built files

# The library survey's outlet file, one row for each library building
LIBRARY_SURVEY = ('https://www.imls.gov/sites/default/files/2026-06/'
                  'pls_fy2024_csv.zip')
OUTLETS = 'pls_fy24_outlet_pud24i.csv'
OUTLETS_ENCODING = 'latin-1'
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
CENTRES_QUERY = ('[out:json][timeout:110];'
                 'area["ISO3166-2"="US-{}"][admin_level=4]->.state;'
                 'nwr["amenity"="community_centre"](area.state);out center;')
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

# NCES's file of schools, kept as downloaded: separated by |, without a
# header row
SCHOOLS = os.path.join(RAW_DATA, 'nces_public_schools.txt')
NCES_ENCODING = 'utf-8'
NCES_DELIMITER = '|'
SCHOOL_ID = 'NCESSCH'
SCHOOL_NAME = 'NAME'
SCHOOL_COLUMNS = (SCHOOL_ID, 'LEAID', SCHOOL_NAME, 'OPSTFIPS', 'STREET',
                  'CITY', 'STATE', 'ZIP', 'STFIP', 'CNTY', 'NMCNTY', 'LOCALE',
                  'LAT', 'LON')

# The schools that are online only: those the school characteristics say
# are, and of the schools new since then, those named so
SCHOOL_CHARACTERISTICS = (
    'https://nces.ed.gov/opengis/rest/services/K12_School_Locations/'
    'EDGE_ADMINDATA_PUBLICSCH_2425/MapServer/1/query')
ONLINE_ONLY = "VIRTUAL='Full Virtual'"
ONLINE_WORDS = re.compile(r'\b(virtual|online)\b', re.I)
PAGE = 2000  # the most the service sends for a request

# NCES's directory of colleges
COLLEGE_DIRECTORY = 'https://nces.ed.gov/ipeds/datacenter/data/HD2024.zip'
DIRECTORY_ENCODING = 'utf-8-sig'  # it starts with a byte-order mark
COLLEGE_ID = 'UNITID'
DEGREES = 'DEGGRANT'
SECTOR = 'SECTOR'
ACTIVE = 'CYACTIVE'
COLLEGE_COLUMNS = (COLLEGE_ID, DEGREES, SECTOR, ACTIVE)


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
    _write_rows(LIBRARIES, LIBRARY_COLUMNS, rows)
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
            answer = pharmacy_build.overpass(CENTRES_QUERY.format(code),
                                             f'{path}.tries')
            if answer is None:
                without.append(code)
                continue
            with open(f'{path}.part', 'w', encoding=ENCODING) as out:
                json.dump(answer, out)
            os.replace(f'{path}.part', path)
        with open(path, encoding=ENCODING) as cached:
            elements = json.load(cached)['elements']
        for element in elements:
            point = element.get('center', element)
            key = (element['type'], element['id'])
            if key in seen or 'lat' not in point:
                continue
            seen.add(key)
            tags = element.get('tags', {})
            features.append({
                'type': 'Feature',
                GEOMETRY: {'type': 'Point',
                           COORDINATES: [point['lon'], point['lat']]},
                PROPERTIES: {OSM_TYPE: element['type'], OSM_ID: element['id'],
                             FOUND_IN: code,
                             TAGS: {tag: tags[tag] for tag in KEPT_TAGS
                                    if tag in tags}}})
    with open(COMMUNITY_CENTRES, 'w', encoding=ENCODING) as out:
        json.dump({'type': 'FeatureCollection', FEATURES: features}, out,
                  separators=(',', ':'))
    print(f'Community centres: {len(features):,}' + (
        f'; no answer from either Overpass server for {", ".join(without)}'
        if without else ''))


def school_rows():
    """The rows of SCHOOLS, by SCHOOL_COLUMNS."""
    with open(SCHOOLS, newline='', encoding=NCES_ENCODING) as nces_file:
        for row in csv.reader(nces_file, delimiter=NCES_DELIMITER):
            yield dict(zip(SCHOOL_COLUMNS, row))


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
                    if ONLINE_WORDS.search(row[SCHOOL_NAME])} - virtual)
    listed = {row[SCHOOL_ID] for row in _characteristics(
        f"{SCHOOL_ID} IN ({','.join(repr(school) for school in named)})",
        os.path.join(cache, 'nces_named_online'))}
    new = set(named) - listed
    _write_rows(ONLINE_SCHOOLS, (SCHOOL_ID,),
                ({SCHOOL_ID: school} for school in sorted(virtual | new)))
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
            _save(_get(SCHOOL_CHARACTERISTICS, form), path)
        with open(path, encoding=ENCODING) as cached:
            page = json.load(cached)[FEATURES]
        rows += [feature['attributes'] for feature in page]
        if len(page) < PAGE:
            return rows
        offset += PAGE


def college_types(cache):
    """Write COLLEGE_TYPES: the directory's COLLEGE_COLUMNS."""
    path = _downloaded(COLLEGE_DIRECTORY, cache)
    with zipfile.ZipFile(path) as packed:
        member, = packed.namelist()
    rows = _zip_rows(path, member, DIRECTORY_ENCODING)
    _write_rows(COLLEGE_TYPES, COLLEGE_COLUMNS, rows)
    print(f'Colleges in the directory: {len(rows):,}')


def _get(url, form=None):
    pharmacy_build.check_time(pharmacy_build.OVERPASS_SECONDS)
    with urllib.request.urlopen(url, data=form, timeout=120) as answer:
        return answer.read()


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


def _write_rows(path, columns, rows):
    os.makedirs(BUILT_DATA, exist_ok=True)
    with open(path, 'w', newline='', encoding=ENCODING) as out:
        writer = csv.DictWriter(out, columns, extrasaction='ignore',
                                lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    return pharmacy_build.run(build_files, __doc__.split('\n\n')[0], argv)


if __name__ == '__main__':
    sys.exit(main())
