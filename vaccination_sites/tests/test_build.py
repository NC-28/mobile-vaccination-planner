"""
Tests for the list of open pharmacies in vaccination_sites/build.py. The rows
are typed in, with the real column names of the registry's two files, so the
rules are checked one by one, in the order of plans/usa_data/pharmacies.md.
"""
import csv
import http.client
import json
import math
import time

import pytest

import areas.query as areas_qry
import data.db_connect as dbc
import states.query as states_qry
import vaccination_sites.build as build
from areas.load import read_areas, tract_file
from geo.distance import latitude
from geo.points import make_point, to_lat_lon
from states.load import read_covered_states

STATES = {'NY', 'NJ', 'DC'}
CITY = 'Provider Business Practice Location Address City Name'
STATE = 'Provider Business Practice Location Address State Name'
ZIP = 'Provider Business Practice Location Address Postal Code'
IN_PUERTO_RICO = {STATE: 'PR'}
RETAIL = '3336C0003X'
LONG_TERM_CARE = '3336L0003X'
LEGAL_NAME = 'Provider Organization Name (Legal Business Name)'


def registry_row(*types, values=None):
    """
    A registry row of a retail pharmacy, or of these types, the first the
    main one, with the real column names, and these values.
    """
    row = {column: '' for column in build.REGISTRY_COLUMNS}
    row.update({
        'NPI': '1871581298', 'Entity Type Code': '2',
        LEGAL_NAME: 'MAIN ST DRUGS INC',
        'Provider First Line Business Practice Location Address': '1 MAIN ST',
        CITY: 'BINGHAMTON',
        STATE: 'NY', ZIP: '139011234'})
    for n, code in enumerate(types or (RETAIL,), start=1):
        row[f'Healthcare Provider Taxonomy Code_{n}'] = code
        row[f'Healthcare Provider Primary Taxonomy Switch_{n}'] = (
            'Y' if n == 1 else 'N')
    row.update(values or {})
    return row


def test_the_check_digit():
    assert build.valid_npi('1871581298')
    assert not build.valid_npi('1871581299')
    assert build.npi_of('101871581298') == '1871581298'
    assert build.npi_of('111871581298') is None
    assert build.npi_of('101871581299') is None


@pytest.mark.parametrize('row, shop_names, rule', [
    (registry_row(), [], None),
    (registry_row(values={'Entity Type Code': '1'}), [],
     build.PERSON_OR_DEACTIVATED),
    (registry_row(values={'NPI Deactivation Date': '05/01/2025'}), [],
     build.PERSON_OR_DEACTIVATED),
    (registry_row(values={'NPI Deactivation Date': '05/01/2025',
                          'NPI Reactivation Date': '06/02/2025'}), [], None),
    (registry_row(values=IN_PUERTO_RICO), [], build.OUTSIDE),
    (registry_row(values=dict(IN_PUERTO_RICO, **{'Entity Type Code': '1'})),
     [], build.PERSON_OR_DEACTIVATED),
    (registry_row('282N00000X', RETAIL, values=IN_PUERTO_RICO), [],
     build.OUTSIDE),
    (registry_row('282N00000X', RETAIL), [], build.NOT_PUBLIC),
    (registry_row('3336M0002X', RETAIL), [], build.NOT_PUBLIC),
    (registry_row(LONG_TERM_CARE, RETAIL), [], None),
    (registry_row(LONG_TERM_CARE), [], build.ONLY_LONG_TERM_CARE),
    (registry_row(LONG_TERM_CARE, RETAIL,
                  values={LEGAL_NAME: 'GENOA HEALTHCARE LLC'}), [],
     build.ONLY_LONG_TERM_CARE),
    (registry_row(LONG_TERM_CARE, RETAIL), ['Genoa Healthcare'],
     build.ONLY_LONG_TERM_CARE),
    (registry_row('183500000X'), [], None),
    (registry_row('332800000X'), [], None),
    (registry_row('207Q00000X'), [], build.NOT_OPEN_TYPE),
], ids=['a retail pharmacy', 'a person', 'a deactivated ID',
        'deactivated and reactivated', 'in Puerto Rico',
        'a person in Puerto Rico', 'a hospital in Puerto Rico', 'a hospital',
        'by mail', 'a nursing home pharmacy that also says retail',
        'a nursing home pharmacy', 'the same from Genoa',
        'the same with Genoa as its shop name', "a pharmacist's shop",
        'a tribal pharmacy', "a doctor's office"])
def test_each_rule(row, shop_names, rule):
    assert build.left_out_by(row, shop_names, STATES) == rule


def test_the_main_type_is_the_marked_one():
    row = registry_row(RETAIL, '3336M0002X', values={
        'Healthcare Provider Primary Taxonomy Switch_1': 'N',
        'Healthcare Provider Primary Taxonomy Switch_2': 'Y'})
    assert build.left_out_by(row, [], STATES) == build.NOT_PUBLIC


def test_the_name_and_the_address():
    row = registry_row()
    assert build.pharmacy(row, ['Main St Drugs', 'Main Street Pharmacy']) == {
        'npi': '1871581298', 'name': 'Main Street Pharmacy',
        'street': '1 MAIN ST', 'city': 'BINGHAMTON', 'state': 'NY',
        'zip': '13901'}
    assert build.pharmacy(row, [])['name'] == 'MAIN ST DRUGS INC'


def test_a_store_of_the_closed_chain_goes_by_its_legal_name():
    row = registry_row(values={LEGAL_NAME: 'WALGREEN CO'})
    assert build.pharmacy(row, ['Rite Aid #17934'])['name'] == 'WALGREEN CO'
    assert build.pharmacy(row, ['Rite Aid #17142', 'Walgreens #17142'])[
        'name'] == 'Walgreens #17142'


def test_one_for_each_shop():
    shop = build.pharmacy(registry_row(), [])
    same = dict(shop, npi='1003001934', street='1  Main St', city='Binghamton')
    other = dict(shop, npi='1003002254', name='CORNER PHARMACY')
    assert build.one_per_shop([shop, same, other]) == [same, other]


def test_the_registry_rows_of_the_ids_wanted():
    lines = [b'"NPI","Entity Type Code","Provider Other Organization Name"\r',
             b'"1871581298","2","<UNAVAIL>"\r',
             b'"1003001934","2","<UNAVAIL>"\r', b'']
    assert list(build._rows(lines, {'1871581298'})) == [
        {'NPI': '1871581298', 'Entity Type Code': '2',
         'Provider Other Organization Name': '<UNAVAIL>'}]


def shop_name(npi, name, created):
    return {'NPI': npi, 'Provider Other Organization Name': name,
            'Created Date': created}


def test_shop_names_come_oldest_first(tmp_path):
    """Of names from one date, the one that sorts last is the newest. An
    empty name is none."""
    base = tmp_path / 'registry.zip'
    files = {
        build.ROWS_CACHE: [registry_row(),
                           registry_row(values={'NPI': '1003001934'})],
        build.NAMES_CACHE: [
            shop_name('1871581298', 'Newer', '03/01/2025'),
            shop_name('1871581298', 'Older', '12/31/2007'),
            shop_name('1871581298', 'Also newer', '03/01/2025'),
            shop_name('1003001934', '', '03/01/2025')]}
    for suffix, rows in files.items():
        with open(f'{base}{suffix}', 'w', newline='',
                  encoding=build.ENCODING) as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    found, shop_names = build.read_registry(
        'https://example.org/registry.zip', {'1871581298', '1003001934'},
        base)
    assert sorted(found) == ['1003001934', '1871581298']
    assert shop_names['1871581298'] == ['Older', 'Also newer', 'Newer']
    assert shop_names['1003001934'] == []


# Where each pharmacy is. Points are typed in as inputs; what's expected comes
# from the rules' constants.
HOME = make_point(42.1, -75.9)


def east(km, point=HOME):
    """A point km east of point."""
    lat, lon = to_lat_lon(point)
    return make_point(lat, lon + km / (111.32 * math.cos(math.radians(lat))))


@pytest.mark.parametrize('apart, mapped_near, found_by, unsure', [
    (0.9, [], build.FOUND_BY_CENSUS, ''),
    (3, [], build.FOUND_BY_CENSUS, build.SET),
    (3, ['supplier'], build.FOUND_BY_SUPPLIERS, ''),
    (3, ['census'], build.FOUND_BY_CENSUS, ''),
    (3, ['census', 'supplier'], build.FOUND_BY_CENSUS, build.SET),
], ids=['close', 'nothing decides', 'a mapped pharmacy at the supplier '
        "list's", "a mapped pharmacy at the Census's", 'mapped at both'])
def test_when_the_two_disagree(apart, mapped_near, found_by, unsure):
    census, supplier = HOME, east(apart)
    mapped = sorted((east(0.1, {'census': census, 'supplier': supplier}[at])
                     for at in mapped_near), key=latitude)
    point, by, marked = build.settle(census, supplier, mapped)
    assert (by, marked) == (found_by, unsure)
    assert point == (supplier if by == build.FOUND_BY_SUPPLIERS else census)


def search_answer(rank, postcode, town, state='US-NY', road='Main Street'):
    return {'lat': '42.1', 'lon': '-75.9', 'place_rank': rank, 'address': {
        'road': road, 'town': town, 'postcode': postcode,
        build.OSM_STATE: state}}


@pytest.mark.parametrize('answer, taken', [
    ([search_answer(30, '13901', 'Binghamton')], True),
    ([search_answer(26, '13905', 'Binghamton')], True),
    ([search_answer(30, '13901', 'Elsewhere')], True),
    ([search_answer(16, '13901', 'Binghamton')], False),
    ([search_answer(30, '14850', 'Ithaca')], False),
    ([search_answer(30, '13901', 'Binghamton', 'US-PA')], False),
    ([search_answer(26, '13901', 'Binghamton', road='Court Street')], False),
    ([search_answer(16, '13901', 'Binghamton'),
      search_answer(30, '13901', 'Binghamton')], True),
], ids=['a house', 'the street in the town', 'a house in the ZIP code',
        'the town itself', 'another town and ZIP code', 'another state',
        'another street', 'the second answer'])
def test_which_answers_of_the_search_count(answer, taken):
    pharmacy = build.pharmacy(registry_row(), [])
    assert (build.osm_point(answer, pharmacy) is not None) == taken


def test_a_census_answer_counts_only_in_its_state():
    answer = ['1 MAIN ST, BINGHAMTON, NY, 13901', '1871581298', '1 MAIN ST',
              'Match', 'Exact', '1 MAIN ST', '-75.9,42.1', '1', 'L', '36',
              '007', '000100', '1000']
    assert build.census_found(answer, '36') == (
        make_point('42.1', '-75.9'), '36007')
    assert build.census_found(answer, '42') is None
    assert build.census_found(answer[:4], '36') is None


def test_the_same_address_needs_the_same_street():
    """The house number, the ZIP code and the first word after the number."""
    key = build.address_key('1 MAIN ST', '139011234')
    assert key == build.address_key('1  Main Street', '13901')
    assert key != build.address_key('1 MAPLE ST', '13901')
    assert key != build.address_key('1 MAIN ST', '13905')
    assert build.address_key('1 N. MAIN', '13901') == (
        build.address_key('1 N MAIN ST', '13901'))
    assert build.address_key('1405 N HIGHLAND AVE', '13901') != (
        build.address_key('1405 S HIGHLAND AVE', '13901'))
    assert build.address_key('24224 NORTHWEST FWY', '77429') == (
        build.address_key('24224 NORTHWEST FRWY', '77429'))
    assert build.address_key('MAIN ST', '13901') is None


def test_two_places_with_one_key_give_no_position():
    def row(street, lat, lon):
        return {'street': street, 'zip': '13901', build.LATITUDE: lat,
                build.LONGITUDE: lon}
    found = build.by_address([
        row('1 MAIN ST', '42.1', '-75.9'),
        row('1 MAIN STREET', '42.1001', '-75.9'),
        row('2 N ELM ST', '42.1', '-75.9'),
        row('2 N OAK ST', '42.2', '-75.9')])
    assert found == {build.address_key('1 MAIN ST', '13901'):
                     make_point('42.1', '-75.9')}


@pytest.mark.parametrize('street, road, same', [
    ('3975 W POWELL RD', 'West Powell Road', True),
    ('3975 W POWELL RD', 'West Olentangy Street', False),
    ('1102 US HIGHWAY 271 N', 'US 271', True),
    ('5 MAIN ST STE 101', 'US 101', False),
    ('100 STATE ST', 'State Street', True),
    ('600 EAST BLVD', 'East Boulevard', True),
    ('600 EAST BLVD', 'East Main Street', False),
    ('112 S STATE ST', 'South State Street', True),
    ('112 S STATE ST', 'North State Street', False),
    ('9 NW STATE ST', 'Northwest State Street', True),
    ('24224 SOUTHWEST FWY', 'Southwest Freeway Frontage Road', True),
])
def test_the_same_street(street, road, same):
    assert build.same_street(street, road) == same


def test_an_address_without_an_answer_is_sent_again(monkeypatch, tmp_path):
    shops = [dict(build.pharmacy(registry_row(), []), npi=npi)
             for npi in ('1871581298', '1003001934')]
    sent = []

    def answer_all_but_the_second(url, fields, content):
        rows = list(csv.reader(content.splitlines()))
        sent.append([row[0] for row in rows])
        return '\n'.join(f'"{row[0]}","{", ".join(row[1:])}","No_Match"'
                         for row in rows if row[0] != '1003001934').encode()
    monkeypatch.setattr(build, '_post_file', answer_all_but_the_second)
    assert list(build.census_answers(shops, tmp_path)) == ['1871581298']
    build.census_answers(shops, tmp_path)
    assert sent == [['1871581298', '1003001934'], ['1003001934']]


def test_corrections_are_applied():
    rows = {npi: dict(build.pharmacy(registry_row(), []), npi=npi, **{
        build.LATITUDE: '42.1', build.LONGITUDE: '-75.9',
        build.LOCATED_BY: build.FOUND_BY_CENSUS, build.UNSURE: build.SET})
        for npi in ('1871581298', '1003001934', '1003004904')}
    missing = build.correct(rows, {
        '1871581298': {build.CHANGE: build.MOVE, build.LATITUDE: '42.2',
                       build.LONGITUDE: '-75.8',
                       build.WHY: 'https://www.example.org/store'},
        '1003004904': {build.CHANGE: build.MOVE, build.LATITUDE: '42.3',
                       build.LONGITUDE: '-75.7',
                       build.WHY: f'https://www.{build.OSM_HOST}/node/1'},
        '1003001934': {build.CHANGE: build.LEAVE_OUT},
        '1003002254': {build.CHANGE: build.MOVE}})
    assert missing == ['1003002254']
    assert list(rows) == ['1871581298', '1003004904']
    found = {npi: {field: row[field] for field in (
        build.LATITUDE, build.LONGITUDE, build.LOCATED_BY, build.UNSURE)}
        for npi, row in rows.items()}
    assert found == {
        '1871581298': {build.LATITUDE: '42.2', build.LONGITUDE: '-75.8',
                       build.LOCATED_BY: build.FOUND_BY_HAND,
                       build.UNSURE: ''},
        '1003004904': {build.LATITUDE: '42.3', build.LONGITUDE: '-75.7',
                       build.LOCATED_BY: build.FOUND_BY_OSM,
                       build.UNSURE: ''}}
    with pytest.raises(ValueError):
        build.correct(rows, {'1871581298': {build.CHANGE: 'mvoe'}})


def test_the_county():
    """The nearest area's, and the Census's for a point across a state
    line, from New York's areas."""
    areas = sorted(read_areas([tract_file('NY')]), key=lambda area: latitude(
        area[dbc.LOCATION]))
    points = [area[dbc.LOCATION] for area in areas]
    an_area = areas[len(areas) // 2]
    county = an_area[areas_qry.COUNTY_FIPS]

    def county_at(point):
        raise AssertionError('the Census is asked only across a state line')
    assert build.county_of(an_area[dbc.LOCATION], '', areas, points,
                           county[:2], county_at) == county
    assert build.county_of(an_area[dbc.LOCATION], '', areas, points, '42',
                           lambda point: '42015') == '42015'


def test_the_census_county_counts_for_its_position_and_100_km(tmp_path):
    """Three pharmacies of New York with the Census's county, Broome: one at
    the Census's position in Broome, one at the supplier list's in another
    county, and one at a position over 100 km from every area of Broome."""
    ny = read_areas([tract_file('NY')])
    broome = next(area for area in ny
                  if area[areas_qry.COUNTY_FIPS] == '36007')
    elsewhere = next(area for area in ny
                     if area[areas_qry.COUNTY_FIPS] == '36001')
    far = read_areas([tract_file('AK')])[0]
    shop = build.pharmacy(registry_row(), [])
    rows = {npi: dict(shop, npi=npi, **build._lat_lon(area[dbc.LOCATION]), **{
        build.COUNTY: '', build.LOCATED_BY: by})
        for npi, area, by in (
            ('1871581298', broome, build.FOUND_BY_CENSUS),
            ('1003001934', elsewhere, build.FOUND_BY_SUPPLIERS),
            ('1003002254', far, build.FOUND_BY_CENSUS))}
    census = {npi: (None, '36007') for npi in rows}
    states = read_covered_states()
    build.add_counties(rows, census, states, {
        state[states_qry.CODE]: state[states_qry.FIPS] for state in states},
        tmp_path)
    assert {npi: row[build.COUNTY] for npi, row in rows.items()} == {
        '1871581298': '36007', '1003001934': '36001'}


def test_every_row_of_the_file():
    with open(build.BUILT_FILE, newline='', encoding=build.ENCODING) as built:
        reader = csv.DictReader(built)
        rows = list(reader)
    assert tuple(reader.fieldnames) == build.FILE_FIELDS
    assert all(build.valid_npi(row[build.ID]) for row in rows)
    assert [row[build.ID] for row in rows] == sorted(
        row[build.ID] for row in rows)
    assert all(bool(row[build.LATITUDE]) == bool(row[build.LONGITUDE])
               == bool(row[build.COUNTY]) for row in rows)
    assert all(None not in row and None not in row.values() for row in rows)


def test_every_correction_has_its_source_and_is_in_the_file():
    with open(build.BUILT_FILE, newline='', encoding=build.ENCODING) as built:
        rows = {row[build.ID]: row for row in csv.DictReader(built)}
    for npi, correction in build.read_corrections().items():
        assert correction[build.WHY].startswith('http')
        if correction[build.CHANGE] == build.MOVE:
            assert (rows[npi][build.LATITUDE], rows[npi][build.LONGITUDE]) == (
                correction[build.LATITUDE], correction[build.LONGITUDE])
        else:
            assert npi not in rows


def test_requests_to_a_service_wait(monkeypatch):
    """OpenStreetMap's search gets one request a second at most."""
    asked = []

    class Answer:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return b'[]'
    monkeypatch.setattr(build.urllib.request, 'urlopen',
                        lambda request, timeout: asked.append(
                            time.monotonic()) or Answer())
    for _ in range(3):
        build.ask('https://example.org/search', service=build.NOMINATIM)
    assert all(later - earlier >= build.PAUSE[build.NOMINATIM]
               for earlier, later in zip(asked, asked[1:]))


def test_overpass_goes_on_with_the_next_try(monkeypatch, tmp_path):
    """A run that finds the first server's tries used goes to the second."""
    tries = tmp_path / 'osm_pharmacies_NY.json.tries'
    tries.write_text(str(build.OVERPASS_TRIES), encoding=build.ENCODING)
    asked = []

    def answer(url, *_):
        asked.append(url)
        return json.dumps({build.OVERPASS_ELEMENTS: []}).encode()
    monkeypatch.setattr(build, 'ask', answer)
    assert build.overpass('query', tries) == {build.OVERPASS_ELEMENTS: []}
    assert asked == [build.OVERPASS[1]]
    assert not tries.exists()


def test_a_state_goes_without_after_every_try(monkeypatch, tmp_path):
    """An answer cut off, or with a remark, counts as a failed try."""
    tries = tmp_path / 'osm_pharmacies_NY.json.tries'
    asked = []

    def broke_off(url, *_):
        asked.append(url)
        if len(asked) % 2:
            raise http.client.IncompleteRead(b'')
        return json.dumps({
            build.OVERPASS_REMARK: 'runtime error: Query timed out',
            build.OVERPASS_ELEMENTS: []}).encode()
    monkeypatch.setattr(build, 'ask', broke_off)
    assert build.overpass('query', tries) is None
    assert asked == [server for server in build.OVERPASS
                     for _ in range(build.OVERPASS_TRIES)]
    assert build.overpass('query', tries) is None
    assert len(asked) == build.OVERPASS_TRIES * len(build.OVERPASS)
