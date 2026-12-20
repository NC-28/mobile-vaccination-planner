"""
Tests for the data checks of each state. Expected values come from the Census
files: the area files of a few states, TEST_STATES, and the county file.
make check_data runs the checks on every state.
"""
import csv

import pytest

import areas.load as areas_load
import candidate_sites.query as candidates_qry
import counties.query as counties_qry
import data.db_connect as dbc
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
    monkeypatch.setattr(areas_load, 'RAW_DATA', str(tmp_path))
    assert checks.main(['CT']) == 1
    printed = capsys.readouterr().out.splitlines()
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
                build.NAME: f'{build.CLOSED_CHAIN.title()} #1'}),
            pharmacy_row('1003010208', '36007', **{
                build.NAME: f'{checks.ECKERD} #10825'})]
    found = checks.pharmacy_checks(rows, '36', checks.PER_PEOPLE)
    assert found == {
        checks.PHARMACY_COUNT: [
            f'6.0 for {checks.PER_PEOPLE:,} people, not {checks.FEWEST} '
            f'to {checks.MOST}'],
        checks.LOCATED: [f'5 of 6, under {checks.LOCATED_SHARE:.0%}'],
        checks.RIGHT_STATE: ['1003002254 is in county 42015'],
        checks.DECIDED: ['1003004904 is unsure, 6.0 km apart'],
        checks.NO_CLOSED_CHAIN: [
            f'1003007386 {build.CLOSED_CHAIN.title()} #1',
            f'1003010208 {checks.ECKERD} #10825']}


def candidate(kind, county):
    """A candidate site of this kind at the center of this county."""
    return {candidates_qry.SITE_TYPE: kind,
            candidates_qry.COUNTY_FIPS: county[counties_qry.FIPS],
            candidates_qry.NAME: 'Example Hall', candidates_qry.ADDRESS: '',
            dbc.LOCATION: county[dbc.LOCATION]}


def test_checks_9_and_10_find_their_faults(monkeypatch):
    """
    On Delaware's three counties: one with a school, one with only a
    community center, which check 9 doesn't count, and one with a library
    placed in another county, over MAX_KM_FROM_COUNTY from every area of its
    own. A county of WITHOUT_SITE is let pass.
    """
    counties = counties_of('10')
    first, second, third = (counties[fips] for fips in sorted(counties))
    far = next(county for county in read_counties()
               if county[counties_qry.STATE_FIPS] != '10'
               and county[counties_qry.STATE_FIPS] != '24')
    sites = [candidate(candidates_qry.SCHOOL, first),
             candidate(candidates_qry.COMMUNITY_CENTER, second),
             {**candidate(candidates_qry.LIBRARY, third),
              dbc.LOCATION: far[dbc.LOCATION]}]
    areas = areas_load.read_areas([areas_load.tract_file('DE')])
    found = checks.candidate_checks(sites, counties, areas)
    assert found == {
        checks.SITES_BY_COUNTY: [
            f'{second[counties_qry.FIPS]} {second[counties_qry.NAME]} '
            'has none'],
        checks.SITES_NEAR: [
            f'Example Hall, , is over {checks.MAX_KM_FROM_COUNTY} km from '
            f'every area of {third[counties_qry.FIPS]}']}
    monkeypatch.setattr(checks, 'WITHOUT_SITE', (second[counties_qry.FIPS],))
    assert checks.candidate_checks(sites, counties, areas)[
        checks.SITES_BY_COUNTY] == []
