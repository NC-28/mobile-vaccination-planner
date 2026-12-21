#!/usr/bin/env python3
"""
Build built_data/pharmacies.csv: the open retail pharmacies of the 50 states
and DC, and where each one is.

Which pharmacies are open comes from Medicare's drug plan networks, and their
names, addresses and kinds from the federal provider registry (NPPES), with
the rules of plans/usa_data/pharmacies.md. Both sources are read as streams,
with HTTP ranges, and never saved whole. Where each one is comes from the
Census Geocoder, then Medicare's supplier list, then OpenStreetMap's search,
with the rules of plans/usa_data/coordinates.md, and the corrections by hand
in data/corrections.csv last. Standard library only.

Run from the repo root: python -m vaccination_sites.build --cache <folder>
What it read stays in the cache folder, a whole file at a time: a drug plan
part, one of the registry's two files, a batch of addresses, a page or an
answer. It stops by itself after TIME_LIMIT seconds, and run again, it goes
on with the first one not read. A file it stopped in is read again from its
start, since a stream can't go on in the middle without the file being
saved. So the registry's main file, 1.1 GB, needs about 2 MB a second to be
read within one run. For a refresh, delete the supplier list's pages, the
mapped pharmacies and their .tries files from the cache, since they have no
version in their names. The answers of the Census and of the search stay:
they're kept by what was sent, so only what's new is asked.
"""
import argparse
import collections
import csv
import http.client
import io
import json
import os
import re
import struct
import sys
import time
import urllib.parse
import urllib.request
import zlib
from datetime import datetime

import areas.load as areas_load
import areas.query as areas_qry
import data.db_connect as dbc
import states.query as states_qry
from counties.query import MAX_KM_FROM_COUNTY
from geo.distance import distance_km, latitude, nearest, within_km
from geo.points import make_point, to_lat_lon
from states.load import read_covered_states

TIME_LIMIT = 9 * 60
ENCODING = 'utf-8'  # of the files it writes and reads
STOPPED = 3  # the exit code of a stop, which argparse doesn't use
CHUNK = 1024 * 1024
DEFLATED = 8  # the zip method that compresses
PARTIAL = 206  # the HTTP answer with the bytes asked for

# Medicare's drug plan networks: the newest file in CMS's catalog
CATALOG = 'https://data.cms.gov/data.json'
DRUG_PLANS = ('Monthly Prescription Drug Plan Formulary and Pharmacy Network '
              'Information')
PART = re.compile(r'^pharmacy networks file .* part (\d+)\.zip$')
PART_BYTES = 8 * 1024 * 1024  # 0.5% more pharmacies than the first 2.5 MB
PHARMACY_NUMBER = 'PHARMACY_NUMBER'  # '10', then the provider ID
NUMBER_START = '10'
PHARMACY_RETAIL = 'PHARMACY_RETAIL'
YES = 'Y'

# The provider registry: the newest monthly file, and its columns
REGISTRY_PAGE = 'https://download.cms.gov/nppes/NPI_Files.html'
REGISTRY_FILE = re.compile(r'NPPES_Data_Dissemination_[A-Za-z]+_\d{4}_V2\.zip')
MAIN_FILE = re.compile(r'^npidata_pfile_[\d-]+\.csv$')
NAMES_FILE = re.compile(r'^othername_pfile_[\d-]+\.csv$')
NPI = 'NPI'
ENTITY = 'Entity Type Code'
LEGAL_NAME = 'Provider Organization Name (Legal Business Name)'
STREET = 'Provider First Line Business Practice Location Address'
CITY = 'Provider Business Practice Location Address City Name'
STATE = 'Provider Business Practice Location Address State Name'
ZIP = 'Provider Business Practice Location Address Postal Code'
DEACTIVATED = 'NPI Deactivation Date'
REACTIVATED = 'NPI Reactivation Date'
TYPE = 'Healthcare Provider Taxonomy Code_{}'
MAIN_TYPE = 'Healthcare Provider Primary Taxonomy Switch_{}'
TYPE_COLUMNS = range(1, 16)
OTHER_NAME = 'Provider Other Organization Name'
OTHER_NAME_TYPE = 'Provider Other Organization Name Type Code'
CREATED = 'Created Date'
REGISTRY_COLUMNS = ([NPI, ENTITY, LEGAL_NAME, STREET, CITY, STATE, ZIP,
                     DEACTIVATED, REACTIVATED]
                    + [TYPE.format(n) for n in TYPE_COLUMNS]
                    + [MAIN_TYPE.format(n) for n in TYPE_COLUMNS])
PERSON = '1'
SHOP_NAME = '3'  # "doing business as"
DATE = '%m/%d/%Y'

# The kinds of pharmacy, by the registry's type codes
HOSPITAL = '28'  # the start of every hospital's code
# institution, mail, home infusion, nuclear and military pharmacies
NOT_FOR_EVERYONE = {'3336I0012X', '3336M0002X', '3336H0001X', '3336N0007X',
                    '332000000X'}
LONG_TERM_CARE = '3336L0003X'
RETAIL = '3336C0003X'
# retail, pharmacy, pharmacist, and tribal or Indian Health Service
OPEN_TYPES = {RETAIL, '333600000X', '183500000X', '332800000X'}
# companies whose long-term care pharmacies serve only institutions
ONLY_INSTITUTIONS = ('GENOA HEALTHCARE', 'HEALTHDIRECT', 'PHARMERICA',
                     'PHARMACY CORPORATION OF AMERICA', 'OMNICARE',
                     'POLARIS')

# A chain that closed all its stores in 2025. Walgreens took some over, and
# the registry still has their old shop name
CLOSED_CHAIN = 'RITE AID'

# Why a pharmacy is left out, in the order of the rules
PERSON_OR_DEACTIVATED = '1 a person, or a deactivated ID'
OUTSIDE = '2 outside the 50 states and DC'
NOT_PUBLIC = ('3 a hospital, institution, mail, home infusion, nuclear or '
              'military pharmacy')
ONLY_LONG_TERM_CARE = '4 long-term care'
NOT_OPEN_TYPE = '6 none of its types is retail, pharmacy, pharmacist or tribal'
RULES = (PERSON_OR_DEACTIVATED, OUTSIDE, NOT_PUBLIC, ONLY_LONG_TERM_CARE,
         NOT_OPEN_TYPE)
SAME_SHOP = 'the same name at the same address'

# The columns of the list, and of the file, which adds where each one is
ID = 'npi'
NAME = 'name'
STREET_NAME = 'street'
TOWN = 'city'
STATE_CODE = 'state'
ZIP_CODE = 'zip'
ADDRESS = (STREET_NAME, TOWN, STATE_CODE, ZIP_CODE)
COUNTY = 'county_fips'
LATITUDE = 'latitude'
LONGITUDE = 'longitude'
LOCATED_BY = 'located_by'
UNSURE = 'unsure'
APART_KM = 'apart_km'
LIST_FIELDS = (ID, NAME) + ADDRESS
FILE_FIELDS = LIST_FIELDS + (COUNTY, LATITUDE, LONGITUDE, LOCATED_BY, UNSURE,
                             APART_KM)
LIST_FILE = 'pharmacy_list.csv'
# the ends of the names of the registry's two files in the cache
ROWS_CACHE = '_rows.csv'
NAMES_CACHE = '_shop_names.csv'

# Where each pharmacy is: the tools in their order, and what each found
CENSUS = ('https://geocoding.geo.census.gov/geocoder/geographies/'
          'addressbatch')
# which county a point is in, by the Census's own lines
CENSUS_POINT = ('https://geocoding.geo.census.gov/geocoder/geographies/'
                'coordinates')
# the 2020 Census's counties, which the app uses
CENSUS_FORM = {'benchmark': 'Public_AR_Current',
               'vintage': 'Census2020_Current'}
CENSUS_BATCH = 5000  # addresses in one request; the most is 10,000
CENSUS_SECONDS = 420  # what one request may take
MATCH = 'Match'
SUPPLIERS = ('https://data.cms.gov/provider-data/api/1/datastore/query/'
             'ct36-nrcq/0')
SUPPLIER_PAGE = 1000  # rows in one request; the most it sends
PHARMACY = 'Pharmacy'  # in the supplier list's specialitieslist
OVERPASS = ('https://overpass-api.de/api/interpreter',
            'https://overpass.private.coffee/api/interpreter')
OVERPASS_TRIES = 4  # on each server
OVERPASS_SECONDS = 120  # what one request may take
OVERPASS_REMARK = 'remark'
# the places of a kind, amenity, in the state with this code
OVERPASS_QUERY = ('[out:json][timeout:110];'
                  'area["ISO3166-2"="US-{code}"][admin_level=4]->.state;'
                  'nwr["amenity"="{amenity}"](area.state);out center;')
# its answer's places, and a place's point: its own, or a way's center
OVERPASS_ELEMENTS = 'elements'
OVERPASS_CENTER = 'center'
OVERPASS_LAT = 'lat'
OVERPASS_LON = 'lon'
OSM_PHARMACY = 'pharmacy'
NOMINATIM = 'https://nominatim.openstreetmap.org/search'
# searches in all, answers kept included: the limit of this build, so a
# refresh that keeps the answers has fewer left
NOMINATIM_MOST = 3000
STREET_RANK = 26  # Nominatim's place_rank of a street; a house is higher
# a direction's letters, and the word that the search writes for them
DIRECTION_WORDS = {'N': 'NORTH', 'S': 'SOUTH', 'E': 'EAST', 'W': 'WEST',
                   'NE': 'NORTHEAST', 'NW': 'NORTHWEST', 'SE': 'SOUTHEAST',
                   'SW': 'SOUTHWEST'}
DIRECTIONS = {*DIRECTION_WORDS, 'NORTH', 'SOUTH', 'EAST', 'WEST'}
STREET_TYPES = {
    'ST', 'STREET', 'RD', 'ROAD', 'AVE', 'AVENUE', 'DR', 'DRIVE', 'LN', 'LANE',
    'BLVD', 'BOULEVARD', 'HWY', 'HIGHWAY', 'PKWY', 'PARKWAY', 'CT', 'COURT',
    'PL', 'PLACE', 'WAY', 'CIR', 'CIRCLE', 'TRL', 'TRAIL'}
# words of a street that aren't its name
NOT_NAMES = DIRECTIONS | STREET_TYPES | {
    'US', 'STATE', 'ROUTE', 'RTE', 'RT', 'SR', 'CR', 'COUNTY'}
# a suite or unit at the end of a street, which the search doesn't find
UNIT = re.compile(r'^(\S+\s+\S+.*?)\s+(#|(STE|SUITE|UNIT|APT|BLDG|SPC)\b).*$',
                  re.I)
OSM_AGENT = 'usa-data-build/1.0'  # OpenStreetMap's services ask for one
OSM_STATE = 'ISO3166-2-lvl4'  # the state of a search's answer, as US-NY
PAUSE = {OVERPASS: 30, NOMINATIM: 1}  # seconds between two requests
SAME_KM = 1  # up to this far apart, the Census's position counts
MAPPED_KM = 0.2  # a mapped pharmacy this close to a position confirms it
DECIDE_KM = 5  # positions further apart than this are decided, by hand too
FOUND_BY_CENSUS = 'census'
FOUND_BY_SUPPLIERS = 'supplier_list'
FOUND_BY_OSM = 'openstreetmap'
FOUND_BY_HAND = 'by_hand'
SET = 'yes'  # in UNSURE
CENSUS_CACHE = 'census.csv'
NOMINATIM_CACHE = 'nominatim.jsonl'
CENSUS_POINT_CACHE = 'census_points.jsonl'

# The file in the repo, and the corrections by hand that it applies last
BUILT_FILE = os.path.join(os.path.dirname(__file__), 'built_data',
                          'pharmacies.csv')
CORRECTIONS = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                           'data', 'corrections.csv')
SOURCE_ID = 'source_id'
CHANGE = 'change'
WHY = 'why'
MOVE = 'move'
LEAVE_OUT = 'leave out'
OSM_HOST = 'openstreetmap.org'  # a correction from it is under its license

stop_at = None  # when it stops by itself


class OutOfTime(Exception):
    """TIME_LIMIT has passed."""


def check_time(seconds=0):
    """Stop unless there's time for a step of these seconds."""
    if stop_at is not None and time.monotonic() + seconds > stop_at:
        raise OutOfTime


def valid_npi(npi):
    """Whether npi is 10 digits whose last is its check digit (Luhn, 80840)."""
    if not re.fullmatch(r'\d{10}', npi):
        return False
    total = 0
    for place, digit in enumerate(reversed('80840' + npi)):
        value = int(digit) * (2 if place % 2 else 1)
        total += value - 9 if value > 9 else value
    return total % 10 == 0


def npi_of(number):
    """The provider ID in a PHARMACY_NUMBER, or None if it isn't one."""
    npi = number[len(NUMBER_START):]
    return npi if number.startswith(NUMBER_START) and valid_npi(npi) else None


def _date(text):
    return datetime.strptime(text, DATE).date() if text else None


def main_type(row):
    """The type marked as the main one, else the first."""
    types = [(row[TYPE.format(n)], row[MAIN_TYPE.format(n)])
             for n in TYPE_COLUMNS if row[TYPE.format(n)]]
    return next((code for code, main in types if main == YES),
                types[0][0] if types else '')


def left_out_by(row, shop_names, states):
    """
    Return the rule that leaves this registry row out, or None if it's kept.
    shop_names are its names as a shop, states the codes of those covered.
    """
    off, on = _date(row[DEACTIVATED]), _date(row[REACTIVATED])
    if row[ENTITY] == PERSON or (off and not (on and on >= off)):
        return PERSON_OR_DEACTIVATED
    if row[STATE] not in states:
        return OUTSIDE
    main = main_type(row)
    if main.startswith(HOSPITAL) or main in NOT_FOR_EVERYONE:
        return NOT_PUBLIC
    types = {row[TYPE.format(n)] for n in TYPE_COLUMNS}
    names = ' '.join([row[LEGAL_NAME]] + shop_names).upper()
    if main == LONG_TERM_CARE and (
            RETAIL not in types
            or any(company in names for company in ONLY_INSTITUTIONS)):
        return ONLY_LONG_TERM_CARE
    if not types & OPEN_TYPES:
        return NOT_OPEN_TYPE
    return None


def pharmacy(row, shop_names):
    """
    The pharmacy of a registry row, named by its newest shop name, the last
    of shop_names. Else, or if that's of the closed chain, its legal name:
    stores of that chain are open under another company now.
    """
    name = shop_names[-1] if shop_names else row[LEGAL_NAME]
    if name.upper().startswith(CLOSED_CHAIN):
        name = row[LEGAL_NAME]
    return dict(zip(LIST_FIELDS, (row[NPI], name, row[STREET], row[CITY],
                                  row[STATE], row[ZIP][:5])))


def one_per_shop(pharmacies):
    """Keep the lowest ID of each name at each address, sorted by ID."""
    shops = {}
    for found in sorted(pharmacies, key=lambda p: p[ID]):
        shop = tuple(' '.join(found[field].upper().split())
                     for field in LIST_FIELDS[1:])
        shops.setdefault(shop, found)
    return list(shops.values())


def _open(url, byte_range=None):
    headers = {'Range': f'bytes={byte_range}'} if byte_range else {}
    answer = urllib.request.urlopen(
        urllib.request.Request(url, headers=headers), timeout=120)
    if byte_range and answer.status != PARTIAL:
        answer.close()
        raise ValueError(f'{url} sent all of it, not bytes {byte_range}')
    return answer


def _read(url, byte_range=None):
    with _open(url, byte_range) as answer:
        return answer.read()


def zip_members(url):
    """
    Return {name: (method, compressed size, where its data starts)} for a
    zip on the web, from its central directory at the end.
    """
    tail = _read(url, '-65536')
    end = tail.rfind(b'PK\x05\x06')
    size, offset = struct.unpack_from('<II', tail, end + 12)
    directory = _read(url, f'{offset}-{offset + size - 1}')
    members, pos = {}, 0
    while pos < len(directory):
        method, packed, name_len, extra_len, note_len, header = (
            struct.unpack_from('<10xH8xI4xHHH8xI', directory, pos))
        name = directory[pos + 46:pos + 46 + name_len].decode()
        if 0xFFFFFFFF in (packed, header):
            raise ValueError(f'{name} is a zip64 member, which is not read')
        local = _read(url, f'{header}-{header + 29}')
        start = header + 30 + sum(struct.unpack_from('<HH', local, 26))
        members[name] = (method, packed, start)
        pos += 46 + name_len + extra_len + note_len
    return members


def newest_drug_plans():
    """The address of the newest drug plan file in CMS's catalog."""
    catalog = json.loads(_read(CATALOG))
    found = [d.get('downloadURL', '') for dataset in catalog['dataset']
             if dataset.get('title', '').startswith(DRUG_PLANS)
             for d in dataset.get('distribution', [])]
    # the name ends with the file's date, such as 2027_20261118.zip
    return max((url for url in found if re.search(r'_\d{8}\.zip$', url)),
               key=lambda url: url[-12:])


def part_numbers(url, method, start):
    """
    The PHARMACY_NUMBER of each retail row in the first PART_BYTES of one
    pharmacy part, a zip of one text file inside the drug plan file.
    """
    data = _read(url, f'{start}-{start + PART_BYTES - 1}')
    if method == DEFLATED:
        data = zlib.decompressobj(-zlib.MAX_WBITS).decompress(data)
    inner_method, = struct.unpack_from('<H', data, 8)
    if inner_method != DEFLATED:
        raise ValueError(f'A pharmacy part of {url} is not compressed')
    text = zlib.decompressobj(-zlib.MAX_WBITS).decompress(
        data[30 + sum(struct.unpack_from('<HH', data, 26)):])
    lines = text.decode('latin-1').split('\n')[:-1]  # the last is cut off
    return {row[PHARMACY_NUMBER]
            for row in csv.DictReader(lines, delimiter='|')
            if row[PHARMACY_RETAIL] == YES}


def read_drug_plans(url, cache):
    """The retail PHARMACY_NUMBERs of every part, each part cached."""
    members = zip_members(url)
    numbers, parts = set(), 0
    for name, (method, _, start) in sorted(members.items()):
        part = PART.match(name)
        if not part:
            continue
        parts += 1
        path = os.path.join(cache, f'{os.path.basename(url)}_part'
                                   f'{part.group(1)}.txt')
        if not os.path.exists(path):
            check_time()
            _write_lines(path, sorted(part_numbers(url, method, start)))
        with open(path, encoding=ENCODING) as part_file:
            numbers.update(part_file.read().split())
    if not parts:
        raise ValueError(f'{url} has no pharmacy networks file')
    return numbers


def newest_registry():
    """The address of the registry's newest monthly file."""
    page = _read(REGISTRY_PAGE).decode('latin-1')
    return urllib.parse.urljoin(REGISTRY_PAGE,
                                REGISTRY_FILE.search(page).group(0))


def member_lines(url, method, packed, start):
    """Yield each line of a compressed member of a zip on the web."""
    if method != DEFLATED:
        raise ValueError(f'A member of {url} is not compressed')
    inflate = zlib.decompressobj(-zlib.MAX_WBITS)
    rest = b''
    with _open(url, f'{start}-{start + packed - 1}') as answer:
        while chunk := answer.read(CHUNK):
            check_time()
            lines = (rest + inflate.decompress(chunk)).split(b'\n')
            rest = lines.pop()
            yield from lines
    yield from (rest + inflate.flush()).split(b'\n')


def _rows(lines, npis):
    """The rows of a registry CSV whose first column is one of npis."""
    lines = iter(lines)
    header = next(csv.reader([next(lines).decode('utf-8-sig').rstrip()]))
    wanted = {npi.encode() for npi in npis}
    for line in lines:
        if line[1:11] in wanted:  # each row starts with "<NPI>",
            yield dict(zip(header, next(csv.reader([line.decode().rstrip()]))))


def read_registry(url, npis, base):
    """
    Return ({NPI: row}, {NPI: shop names, the oldest first}) for these IDs,
    from the main file and the file of other names, each cached with only
    the columns used, in files whose names start with base.
    """
    rows_path, names_path = f'{base}{ROWS_CACHE}', f'{base}{NAMES_CACHE}'
    if not (os.path.exists(rows_path) and os.path.exists(names_path)):
        members = zip_members(url)
    if not os.path.exists(rows_path):
        main = next(m for name, m in members.items() if MAIN_FILE.match(name))
        write_rows(rows_path, REGISTRY_COLUMNS,
                   ({c: row[c] for c in REGISTRY_COLUMNS}
                    for row in _rows(member_lines(url, *main), npis)))
    if not os.path.exists(names_path):
        names = next(m for name, m in members.items()
                     if NAMES_FILE.match(name))
        write_rows(names_path, (NPI, OTHER_NAME, CREATED),
                   ({c: row[c] for c in (NPI, OTHER_NAME, CREATED)}
                    for row in _rows(member_lines(url, *names), npis)
                    if row[OTHER_NAME_TYPE] == SHOP_NAME))
    with open(rows_path, newline='', encoding=ENCODING) as rows_file:
        rows = {row[NPI]: row for row in csv.DictReader(rows_file)}
    with open(names_path, newline='', encoding=ENCODING) as names_file:
        # of names from the same date, the one that sorts last counts
        named = sorted(csv.DictReader(names_file),
                       key=lambda row: (_date(row[CREATED]), row[OTHER_NAME]))
    shop_names = collections.defaultdict(list)
    for row in named:
        if row[OTHER_NAME].strip():
            shop_names[row[NPI]].append(row[OTHER_NAME])
    return rows, shop_names


def _write_lines(path, lines):
    with open(f'{path}.part', 'w', encoding=ENCODING) as out:
        out.writelines(f'{line}\n' for line in lines)
    os.replace(f'{path}.part', path)


def write_rows(path, fields, rows):
    """Write a CSV file whole, or not at all if this stops on the way."""
    with open(f'{path}.part', 'w', newline='', encoding=ENCODING) as out:
        writer = csv.DictWriter(out, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    os.replace(f'{path}.part', path)


def build_list(cache):
    """Make the list of open pharmacies in the cache, and print its counts."""
    plans = newest_drug_plans()
    numbers = read_drug_plans(plans, cache)
    npis = {npi for npi in map(npi_of, numbers) if npi}
    print(f'Drug plans: {plans}')
    print(f'  retail pharmacies read: {len(numbers):,}. Of them without "10" '
          f'and a valid ID after it: {len(numbers) - len(npis):,}')
    registry = newest_registry()
    # rows read for the IDs of this drug plan file
    rows, shop_names = read_registry(registry, npis, os.path.join(
        cache, f'{os.path.basename(registry)}_for_{os.path.basename(plans)}'))
    print(f'Registry: {registry}')
    print(f'  found: {len(rows):,}')
    states = {state[states_qry.CODE] for state in read_covered_states()}
    left_out, kept = collections.Counter(), []
    for npi in sorted(rows):
        rule = left_out_by(rows[npi], shop_names[npi], states)
        if rule:
            left_out[rule] += 1
        else:
            kept.append(pharmacy(rows[npi], shop_names[npi]))
    shops = one_per_shop(kept)
    for rule in RULES:
        print(f'  left out by {rule}: {left_out[rule]:,}')
    print(f'Kept: {len(kept):,}. One for each shop: {len(shops):,} '
          f'({SAME_SHOP}: {len(kept) - len(shops):,})')
    by_state = collections.Counter(shop[STATE_CODE] for shop in shops)
    print('One for each shop, by state: ' + ', '.join(
        f'{state} {by_state[state]:,}' for state in sorted(by_state)))
    write_rows(os.path.join(cache, LIST_FILE), LIST_FIELDS, shops)
    return shops


def ask(url, data=None, headers=None, service=None, timeout=120):
    """
    The answer to a request. For a service of PAUSE, it waits until its
    seconds have passed since the last answer of that service came in.
    """
    if service:
        time.sleep(max(0, _asked.get(service, 0) + PAUSE[service]
                       - time.monotonic()))
    request = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return answer.read()
    finally:
        if service:
            _asked[service] = time.monotonic()


_asked = {}  # service -> when its last answer came in


def census_answers(pharmacies, cache):
    """
    Return {ID: answer} of the Census Geocoder for these pharmacies. Every
    answer is kept in the cache, with the address sent first, and an address
    is sent only once.
    """
    path = os.path.join(cache, CENSUS_CACHE)
    answers = {}
    if os.path.exists(path):
        with open(path, newline='', encoding=ENCODING) as cached:
            answers = {row[1]: row for row in csv.reader(cached)}
    sent = {p[ID]: ', '.join(p[field] for field in ADDRESS)
            for p in pharmacies}
    waiting = [p for p in pharmacies
               if answers.get(p[ID], [None])[0] != sent[p[ID]]]
    for start in range(0, len(waiting), CENSUS_BATCH):
        check_time(CENSUS_SECONDS)
        batch = waiting[start:start + CENSUS_BATCH]
        lines = io.StringIO()
        csv.writer(lines).writerows([p[ID]] + [p[f] for f in ADDRESS]
                                    for p in batch)
        answer = _post_file(CENSUS, CENSUS_FORM, lines.getvalue())
        rows = [[sent[row[0]]] + row for row in csv.reader(
            answer.decode('utf-8', 'replace').splitlines())
            if row and row[0] in sent]
        with open(path, 'a', newline='', encoding=ENCODING) as cached:
            csv.writer(cached, lineterminator='\n').writerows(rows)
        answers.update((row[1], row) for row in rows)
    return {npi: answers[npi] for npi in sent
            if answers.get(npi, [None])[0] == sent[npi]}


def _post_file(url, fields, content):
    """Send a form with these fields and the file addressFile."""
    boundary = 'usa-data-build'
    parts = [f'--{boundary}\r\nContent-Disposition: form-data; '
             f'name="{name}"\r\n\r\n{value}\r\n'
             for name, value in fields.items()]
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; '
                 'name="addressFile"; filename="addresses.csv"\r\n'
                 f'Content-Type: text/csv\r\n\r\n{content}\r\n'
                 f'--{boundary}--\r\n')
    return ask(url, ''.join(parts).encode(), {
        'Content-Type': f'multipart/form-data; boundary={boundary}'},
        timeout=CENSUS_SECONDS)


def census_found(answer, state_fips):
    """
    The (point, county FIPS) of a Census answer, a row of its file after
    the address sent, or None if it didn't match in the address's state.
    """
    if len(answer) < 11 or answer[3] != MATCH or answer[9] != state_fips:
        return None
    lon, lat = answer[6].split(',')
    return make_point(lat, lon), answer[9] + answer[10]


def address_key(street, zip_code):
    """
    The same address: the house number, the ZIP code, and the first word of
    the street after the number, in small letters and without stops. None
    without a number or a word after it.
    """
    words = [word for word in (word.strip('.,').lower()
                               for word in street.split()) if word]
    if len(words) < 2 or not words[0][0].isdigit():
        return None
    return words[0], zip_code[:5], words[1]


def _words(text):
    """The words of text in capitals, without stops."""
    return re.findall(r'[A-Z0-9]+', text.upper())


def _street_words(street):
    """The words of a street after its house number, without a unit."""
    parts = UNIT.sub(r'\1', street).split(maxsplit=1)
    return _words(parts[1]) if len(parts) == 2 else []


def supplier_positions(cache):
    """
    Return {address key: point} of the pharmacies in Medicare's supplier
    list, read SUPPLIER_PAGE rows at a time, each page cached.
    """
    total = json.loads(ask(f'{SUPPLIERS}?count=true&results=false'))['count']
    rows = []
    for offset in range(0, total, SUPPLIER_PAGE):
        path = os.path.join(cache, f'supplier_list_{offset}.csv')
        if not os.path.exists(path):
            check_time()
            page = json.loads(ask(
                f'{SUPPLIERS}?limit={SUPPLIER_PAGE}&offset={offset}'))
            write_rows(path, ('street', 'zip', LATITUDE, LONGITUDE), (
                {'street': row['practiceaddress1'],
                 'zip': row['practicezip9code'],
                 LATITUDE: row['latitude'], LONGITUDE: row['longitude']}
                for row in page['results']
                if PHARMACY in row['specialitieslist']))
        with open(path, newline='', encoding=ENCODING) as page_file:
            rows.extend(csv.DictReader(page_file))
    return by_address(rows)


def by_address(rows):
    """
    Return {address key: point} of rows with a street, zip and position. Two
    places over SAME_KM apart with one key, such as the same number on two
    streets that start with the same direction, give no point, since nothing
    tells which is meant.
    """
    positions, far_apart = {}, set()
    for row in rows:
        key = address_key(row['street'], row['zip'])
        if key and row[LATITUDE] and row[LONGITUDE]:
            point = make_point(row[LATITUDE], row[LONGITUDE])
            if key in positions and distance_km(
                    positions[key], point) > SAME_KM:
                far_apart.add(key)
            positions.setdefault(key, point)
    return {key: point for key, point in positions.items()
            if key not in far_apart}


def mapped_pharmacies(codes, cache):
    """
    Return {state code: points sorted by latitude} of the pharmacies mapped
    on OpenStreetMap, each state cached. A state that fails on both servers
    is left out.
    """
    mapped = {}
    for code in codes:
        path = os.path.join(cache, f'osm_pharmacies_{code}.json')
        if not os.path.exists(path):
            query = OVERPASS_QUERY.format(code=code, amenity=OSM_PHARMACY)
            answer = overpass(query, f'{path}.tries')
            if answer is None:
                print(f'  {code}: no answer from either Overpass server')
                continue
            with open(f'{path}.part', 'w', encoding=ENCODING) as out:
                json.dump([[e.get(OVERPASS_LAT, e.get(OVERPASS_CENTER, {})
                                  .get(OVERPASS_LAT)),
                            e.get(OVERPASS_LON, e.get(OVERPASS_CENTER, {})
                                  .get(OVERPASS_LON))]
                           for e in answer[OVERPASS_ELEMENTS]], out)
            os.replace(f'{path}.part', path)
        with open(path, encoding=ENCODING) as cached:
            mapped[code] = sorted((make_point(lat, lon)
                                   for lat, lon in json.load(cached)),
                                  key=latitude)
    return mapped


def overpass(query, tries_path):
    """
    Its answer: OVERPASS_TRIES on each server, in turn. Else None. The tries
    that failed are counted in the file tries_path, so that the next run
    goes on with the next try.
    """
    tries = 0
    if os.path.exists(tries_path):
        with open(tries_path, encoding=ENCODING) as counted:
            tries = int(counted.read())
    while tries < OVERPASS_TRIES * len(OVERPASS):
        server = OVERPASS[tries // OVERPASS_TRIES]
        check_time(OVERPASS_SECONDS)
        try:
            answer = json.loads(ask(
                server, urllib.parse.urlencode({'data': query}).encode(),
                {'User-Agent': OSM_AGENT}, OVERPASS, OVERPASS_SECONDS))
            if OVERPASS_REMARK not in answer:  # a remark says it broke off
                if os.path.exists(tries_path):
                    os.remove(tries_path)
                return answer
            print(f'  {server}: {answer[OVERPASS_REMARK]}')
        except (OSError, ValueError, http.client.HTTPException) as err:
            print(f'  {server}: {err}')
        tries += 1
        with open(tries_path, 'w', encoding=ENCODING) as counted:
            counted.write(str(tries))
    return None


def settle(census, supplier, mapped):
    """
    Return (point, found by, unsure) for a pharmacy both tools found, by the
    rule of plans/usa_data/coordinates.md: up to SAME_KM apart the Census;
    further, the one of the two with a mapped pharmacy within MAPPED_KM, if
    only one has; else the Census, unsure. mapped are sorted by latitude.
    """
    if distance_km(census, supplier) <= SAME_KM:
        return census, FOUND_BY_CENSUS, ''
    census_mapped, supplier_mapped = (
        bool(mapped) and distance_km(
            point, mapped[nearest(point, mapped)]) <= MAPPED_KM
        for point in (census, supplier))
    if supplier_mapped and not census_mapped:
        return supplier, FOUND_BY_SUPPLIERS, ''
    decided = census_mapped and not supplier_mapped
    return census, FOUND_BY_CENSUS, '' if decided else SET


def osm_point(answer, pharmacy):
    """
    The point of the first place in an answer of OpenStreetMap's search that
    is a building, a house number or the street, on the pharmacy's street,
    in its state, and in its ZIP code or town. Else None.
    """
    for place in answer:
        address = place.get('address', {})
        towns = {address.get(kind, '').upper() for kind in (
            'city', 'town', 'village', 'hamlet', 'municipality')}
        if (place.get('place_rank', 0) >= STREET_RANK
                and same_street(pharmacy[STREET_NAME], address.get('road', ''))
                and address.get(OSM_STATE) == f'US-{pharmacy[STATE_CODE]}'
                and (address.get('postcode', '')[:5] == pharmacy[ZIP_CODE]
                     or pharmacy[TOWN].upper() in towns)):
            return make_point(place['lat'], place['lon'])
    return None


def same_street(street, road):
    """
    Whether road shares a word of street's name, after its number and
    without a unit. A street of only NOT_NAMES, such as State St or East
    Blvd, has to have the same words as road, but for STREET_TYPES, with a
    direction's letters read as its word: S State St is South State Street.
    """
    words, road_words = set(_street_words(street)), set(_words(road))
    if words - NOT_NAMES:
        return bool((words - NOT_NAMES) & road_words)
    street_name, road_name = (
        {DIRECTION_WORDS.get(word, word) for word in found - STREET_TYPES}
        for found in (words, road_words))
    return bool(words) and street_name == road_name


def osm_search(pharmacies, cache):
    """
    Return {ID: point} found by OpenStreetMap's search, one request a
    second and NOMINATIM_MOST in all. Every answer is kept in the cache.
    """
    path = os.path.join(cache, NOMINATIM_CACHE)
    answers = {}
    if os.path.exists(path):
        with open(path, encoding=ENCODING) as cached:
            answers = dict(json.loads(line) for line in cached)
    found, not_asked = {}, 0
    for p in pharmacies:
        query = dict(street=UNIT.sub(r'\1', p[STREET_NAME]), city=p[TOWN],
                     state=p[STATE_CODE], postalcode=p[ZIP_CODE],
                     countrycodes='us', format='jsonv2', addressdetails=1)
        key = urllib.parse.urlencode(query)
        if key not in answers:
            if len(answers) >= NOMINATIM_MOST:
                not_asked += 1
                continue
            check_time()
            answers[key] = json.loads(ask(f'{NOMINATIM}?{key}', None, {
                'User-Agent': OSM_AGENT}, NOMINATIM))
            with open(path, 'a', encoding=ENCODING) as cached:
                cached.write(json.dumps([key, answers[key]]) + '\n')
        point = osm_point(answers[key], p)
        if point:
            found[p[ID]] = point
    if not_asked:
        print(f'  not searched, after {NOMINATIM_MOST} searches: {not_asked}')
    return found


def read_corrections():
    """The corrections by hand, by the ID they're for."""
    with open(CORRECTIONS, newline='', encoding=ENCODING) as corrections:
        return {row[SOURCE_ID]: row for row in csv.DictReader(corrections)}


def correct(rows, corrections):
    """
    Apply the corrections to the file's rows, {ID: row}, and return the IDs
    of those that aren't there.
    """
    missing = sorted(set(corrections) - set(rows))
    for npi, correction in corrections.items():
        if correction[CHANGE] not in (MOVE, LEAVE_OUT):
            raise ValueError(f'{npi}: no change called {correction[CHANGE]}')
        if npi not in rows:
            continue
        if correction[CHANGE] == LEAVE_OUT:
            del rows[npi]
        else:
            found_by = (FOUND_BY_OSM if OSM_HOST in correction[WHY]
                        else FOUND_BY_HAND)
            rows[npi].update({LATITUDE: correction[LATITUDE],
                              LONGITUDE: correction[LONGITUDE], UNSURE: '',
                              LOCATED_BY: found_by})
    return missing


def county_of(point, address_county, areas, area_points, state_fips,
              county_at):
    """
    The county of a pharmacy at point: address_county, the Census's for its
    address, else that of the nearest area. If that's in another state than
    state_fips, the address's, as near a state line, county_at(point) gives
    the county the point is in. areas and their area_points are sorted by
    latitude.
    """
    county = address_county or areas[nearest(point, area_points)][
        areas_qry.COUNTY_FIPS]
    if not county.startswith(state_fips):
        county = county_at(point) or county
    return county


def census_county(point, cache):
    """
    The county that the Census puts point in, or None. Every answer is kept
    in the cache.
    """
    lat, lon = to_lat_lon(point)
    key = f'{lat},{lon}'
    path = os.path.join(cache, CENSUS_POINT_CACHE)
    answers = {}
    if os.path.exists(path):
        with open(path, encoding=ENCODING) as cached:
            answers = dict(json.loads(line) for line in cached)
    if key not in answers:
        check_time()
        query = urllib.parse.urlencode(dict(
            CENSUS_FORM, x=lon, y=lat, layers='Counties', format='json'))
        found = json.loads(ask(f'{CENSUS_POINT}?{query}'))['result'][
            'geographies'].get('Counties', [])
        answers[key] = found[0]['GEOID'] if found else None
        with open(path, 'a', encoding=ENCODING) as cached:
            cached.write(json.dumps([key, answers[key]]) + '\n')
    return answers[key]


def _number(value, places):
    return f'{float(value):.{places}f}'


def build_file(cache):
    """Find where each pharmacy is, write BUILT_FILE, and print the counts."""
    pharmacies = build_list(cache)
    states = read_covered_states()
    state_fips = {s[states_qry.CODE]: s[states_qry.FIPS] for s in states}
    print('Census Geocoder:')
    answers = census_answers(pharmacies, cache)
    census = {p[ID]: found for p in pharmacies if p[ID] in answers and (
        found := census_found(answers[p[ID]], state_fips[p[STATE_CODE]]))}
    _share('  found', len(census), len(pharmacies))
    print('Supplier list:')
    suppliers = supplier_positions(cache)
    supplier = {p[ID]: suppliers[key] for p in pharmacies if (
        key := address_key(p[STREET_NAME], p[ZIP_CODE])) in suppliers}
    _share('  with the Census, found', len(set(census) | set(supplier)),
           len(pharmacies))
    print('Mapped pharmacies:')
    mapped = mapped_pharmacies(sorted(state_fips), cache)
    rows = locate(pharmacies, census, supplier, mapped)
    print('OpenStreetMap\'s search:')
    for npi, point in osm_search(
            [p for p in pharmacies if not rows[p[ID]][LATITUDE]],
            cache).items():
        rows[npi].update(_lat_lon(point), **{LOCATED_BY: FOUND_BY_OSM})
    missing = correct(rows, read_corrections())
    if missing:
        print(f'Corrections for IDs not in the list: {", ".join(missing)}')
    add_counties(rows, census, states, state_fips, cache)
    _share('With coordinates', sum(bool(row[LATITUDE])
                                   for row in rows.values()), len(rows))
    write_rows(BUILT_FILE, FILE_FIELDS, (rows[npi] for npi in sorted(rows)))
    print(f'Written: {BUILT_FILE}')


def locate(pharmacies, census, supplier, mapped):
    """
    The file's rows, {ID: row}, with the positions that the Census and the
    supplier list found, and how far apart they are, without a county yet.
    """
    rows, apart = {}, []
    for p in pharmacies:
        npi, point, by, unsure, km = p[ID], None, '', '', ''
        if npi in census and npi in supplier:
            apart.append(distance_km(census[npi][0], supplier[npi]))
            km = _number(apart[-1], 1)
            point, by, unsure = settle(census[npi][0], supplier[npi],
                                       mapped.get(p[STATE_CODE], []))
        elif npi in census:
            point, by = census[npi][0], FOUND_BY_CENSUS
        elif npi in supplier:
            point, by = supplier[npi], FOUND_BY_SUPPLIERS
        rows[npi] = dict(p, **_lat_lon(point), **{
            COUNTY: '', LOCATED_BY: by, UNSURE: unsure, APART_KM: km})
    _share('  over 1 km apart, of those both found',
           sum(km > SAME_KM for km in apart), len(apart))
    _share(f'  over {DECIDE_KM} km apart', sum(km > DECIDE_KM for km in apart),
           len(apart))
    return rows


def add_counties(rows, census, states, state_fips, cache):
    """
    Give each row with a position its county, and leave out by name one
    that's over MAX_KM_FROM_COUNTY from every area of it. The Census's
    county counts only for the Census's position.
    """
    areas = sorted((area for state in states for area in areas_load.read_areas(
        [areas_load.tract_file(state[states_qry.CODE])])),
        key=lambda area: latitude(area[dbc.LOCATION]))
    area_points = [area[dbc.LOCATION] for area in areas]
    county_points = areas_load.points_by_county(areas)
    for npi, row in list(rows.items()):
        if row[LATITUDE]:
            point = make_point(row[LATITUDE], row[LONGITUDE])
            row[COUNTY] = county_of(
                point, census[npi][1] if row[LOCATED_BY] == FOUND_BY_CENSUS
                else '', areas, area_points,
                state_fips[row[STATE_CODE]],
                lambda point: census_county(point, cache))
            if not within_km(point, county_points[row[COUNTY]],
                             MAX_KM_FROM_COUNTY):
                print(f'Left out, too far from its county: {row[NAME]}, '
                      f'{", ".join(row[field] for field in ADDRESS)}')
                del rows[npi]


def _lat_lon(point):
    if point is None:
        return {LATITUDE: '', LONGITUDE: ''}
    lat, lon = to_lat_lon(point)
    return {LATITUDE: _number(lat, 6), LONGITUDE: _number(lon, 6)}


def _share(what, part, whole):
    print(f'{what}: {part:,} of {whole:,}, {100 * part / whole:.1f}%')


def run(build, description, argv=None):
    """
    Run build(cache) with the cache folder that argv names, until it's done
    or TIME_LIMIT has passed. Returns the exit code: 0, or STOPPED.
    """
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--cache', required=True,
                        help='the folder for what was read')
    args = parser.parse_args(argv)
    os.makedirs(args.cache, exist_ok=True)
    global stop_at
    stop_at = time.monotonic() + TIME_LIMIT
    try:
        build(args.cache)
    except OutOfTime:
        print(f'Stopped after {TIME_LIMIT} seconds. Run it again to go on.')
        return STOPPED
    return 0


def main(argv=None):
    return run(build_file, __doc__.split('\n\n')[0], argv)


if __name__ == '__main__':
    sys.exit(main())
