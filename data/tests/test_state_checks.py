"""
Tests for the data checks of each state. Expected values come from the Census
files: the area files of a few states, TEST_STATES, and the county file.
make check_data runs the checks on every state.
"""
import csv
import shutil

import pytest

import areas.load as areas_load
import data.state_checks as checks
import vaccination_sites.build as build
from counties.load import read_counties


def counties_of(state_fips):
    return {county['fips']: county for county in read_counties()
            if county['state_fips'] == state_fips}


def file_rows(path):
    with open(path, newline='', encoding='utf-8-sig') as tract_file:
        return list(csv.DictReader(tract_file))


@pytest.mark.parametrize('code', areas_load.TEST_STATES)
def test_every_county_adds_up_in_the_files(code):
    path = areas_load.tract_file(code)
    state_fips = file_rows(path)[0]['STATEFP']
    assert checks.areas_add_up(areas_load.read_areas([path]),
                               counties_of(state_fips)) == []


def test_a_county_with_one_person_less_is_found(tmp_path):
    rows = file_rows(areas_load.tract_file('NY'))
    changed = rows[0]
    changed['POPULATION'] = str(int(changed['POPULATION']) - 1)
    copy = tmp_path / 'census_tracts_ny.txt'
    with open(copy, 'w', newline='', encoding='utf-8') as tract_file:
        writer = csv.DictWriter(tract_file, fieldnames=list(changed))
        writer.writeheader()
        writer.writerows(rows)
    fips = changed['STATEFP'] + changed['COUNTYFP']
    counties = counties_of(changed['STATEFP'])
    population = counties[fips]['population']
    assert checks.areas_add_up(areas_load.read_areas([copy]), counties) == [
        f'{fips} has {population - 1} people in its areas and '
        f'{population} in the county file']


def test_a_state_without_its_area_file_fails(monkeypatch, tmp_path, capsys):
    shutil.copy(areas_load.tract_file('NY'), tmp_path)
    monkeypatch.setattr(areas_load, 'RAW_DATA', str(tmp_path))
    assert checks.main(['NY', 'CT']) == 1
    printed = capsys.readouterr().out.splitlines()
    assert any(line.startswith('NY  1 areas add up: passed  ')
               for line in printed)
    assert any(line.startswith('CT  1 areas add up: FAILED  ')
               for line in printed)
    assert 'CT 1 areas add up: There is no area file for CT' in printed


def pharmacy_row(npi, county, **values):
    row = dict.fromkeys(build.FILE_FIELDS, '')
    row.update({build.ID: npi, build.NAME: 'MAIN ST DRUGS',
                build.STATE_CODE: 'NY',
                build.COUNTY: county, build.LATITUDE: '42.1' if county else '',
                build.LONGITUDE: '-75.9' if county else ''}, **values)
    return row


def test_each_pharmacy_check_finds_its_fault():
    """Checks 2, 3, 5, 6 and 7, on rows typed in: one pharmacy for
    PER_PEOPLE people is too few, and each row has one fault."""
    rows = [pharmacy_row('1871581298', '36007'),
            pharmacy_row('1003001934', ''),
            pharmacy_row('1003002254', '42015'),
            pharmacy_row('1003004904', '36007', **{
                build.UNSURE: build.SET, build.APART_KM: '6.0'}),
            pharmacy_row('1003007386', '36007', **{
                build.NAME: f'{build.CLOSED_CHAIN.title()} #1'})]
    found = checks.pharmacy_checks(rows, '36', checks.PER_PEOPLE)
    assert found == {
        checks.PHARMACY_COUNT: [
            f'5.0 for {checks.PER_PEOPLE:,} people, not {checks.FEWEST} '
            f'to {checks.MOST}'],
        checks.LOCATED: [f'4 of 5, under {checks.LOCATED_SHARE:.0%}'],
        checks.RIGHT_STATE: ['1003002254 is in county 42015'],
        checks.DECIDED: ['1003004904 is unsure, 6.0 km apart'],
        checks.NO_CLOSED_CHAIN: [
            f'1003007386 {build.CLOSED_CHAIN.title()} #1']}
