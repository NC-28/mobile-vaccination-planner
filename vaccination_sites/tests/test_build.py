"""
Tests for the list of open pharmacies in vaccination_sites/build.py. The rows
are typed in, with the real column names of the registry's two files, so the
rules are checked one by one, in the order of plans/usa_data/pharmacies.md.
"""
import csv

import pytest

import vaccination_sites.build as build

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
        with open(f'{base}{suffix}', 'w', newline='', encoding='utf-8') as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    found, shop_names = build.read_registry(
        'https://example.org/registry.zip', {'1871581298', '1003001934'},
        base)
    assert sorted(found) == ['1003001934', '1871581298']
    assert shop_names['1871581298'] == ['Older', 'Also newer', 'Newer']
    assert shop_names['1003001934'] == []
    assert build.pharmacy(found['1003001934'], shop_names['1003001934'])[
        'name'] == 'MAIN ST DRUGS INC'
