#!/usr/bin/env python3
"""
Build the list of open retail pharmacies of the 50 states and DC.

Which pharmacies are open comes from Medicare's drug plan networks, and their
names, addresses and kinds from the federal provider registry (NPPES), with
the rules of plans/usa_data/pharmacies.md. Both sources are read as streams,
with HTTP ranges, and never saved whole. Standard library only.

Run from the repo root: python -m vaccination_sites.build --cache <folder>
What it read stays in the cache folder, a whole file at a time: a drug plan
part, or one of the registry's two files. It stops by itself after
TIME_LIMIT seconds, and run again, it goes on with the first file not
read. A file it stopped in is read again from its start, since a stream
can't go on in the middle without the file being saved. So the registry's
main file, 1.1 GB, needs about 2 MB a second to be read within one run.
"""
import argparse
import collections
import csv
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

import states.query as states_qry
from states.load import read_covered_states

TIME_LIMIT = 9 * 60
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

# The list, sorted by ID
LIST_FIELDS = ('npi', 'name', 'street', 'city', 'state', 'zip')
LIST_FILE = 'pharmacy_list.csv'
# the ends of the names of the registry's two files in the cache
ROWS_CACHE = '_rows.csv'
NAMES_CACHE = '_shop_names.csv'

stop_at = None  # when it stops by itself


class OutOfTime(Exception):
    """TIME_LIMIT has passed."""


def check_time():
    if stop_at is not None and time.monotonic() > stop_at:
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
    for found in sorted(pharmacies, key=lambda p: p['npi']):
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
        with open(path, encoding='utf-8') as part_file:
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
        _write_rows(rows_path, REGISTRY_COLUMNS,
                    ({c: row[c] for c in REGISTRY_COLUMNS}
                     for row in _rows(member_lines(url, *main), npis)))
    if not os.path.exists(names_path):
        names = next(m for name, m in members.items()
                     if NAMES_FILE.match(name))
        _write_rows(names_path, (NPI, OTHER_NAME, CREATED),
                    ({c: row[c] for c in (NPI, OTHER_NAME, CREATED)}
                     for row in _rows(member_lines(url, *names), npis)
                     if row[OTHER_NAME_TYPE] == SHOP_NAME))
    with open(rows_path, newline='', encoding='utf-8') as rows_file:
        rows = {row[NPI]: row for row in csv.DictReader(rows_file)}
    with open(names_path, newline='', encoding='utf-8') as names_file:
        # of names from the same date, the one that sorts last counts
        named = sorted(csv.DictReader(names_file),
                       key=lambda row: (_date(row[CREATED]), row[OTHER_NAME]))
    shop_names = collections.defaultdict(list)
    for row in named:
        if row[OTHER_NAME].strip():
            shop_names[row[NPI]].append(row[OTHER_NAME])
    return rows, shop_names


def _write_lines(path, lines):
    with open(f'{path}.part', 'w', encoding='utf-8') as out:
        out.writelines(f'{line}\n' for line in lines)
    os.replace(f'{path}.part', path)


def _write_rows(path, fields, rows):
    """Write a CSV file whole, or not at all if this stops on the way."""
    with open(f'{path}.part', 'w', newline='', encoding='utf-8') as out:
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
    by_state = collections.Counter(shop['state'] for shop in shops)
    print('One for each shop, by state: ' + ', '.join(
        f'{state} {by_state[state]:,}' for state in sorted(by_state)))
    _write_rows(os.path.join(cache, LIST_FILE), LIST_FIELDS, shops)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--cache', required=True,
                        help='the folder for what was read')
    args = parser.parse_args(argv)
    os.makedirs(args.cache, exist_ok=True)
    global stop_at
    stop_at = time.monotonic() + TIME_LIMIT
    try:
        build_list(args.cache)
    except OutOfTime:
        print(f'Stopped after {TIME_LIMIT} seconds. Run it again to go on.')
        return STOPPED
    return 0


if __name__ == '__main__':
    sys.exit(main())
