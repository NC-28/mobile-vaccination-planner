"""
The build step's rules, on rows and answers typed in with the names that the
build steps give the sources' columns and keys. Nothing in it reads the web.
"""
import csv
import json
import re

import candidate_sites.build as build
import states.query as states_qry
import vaccination_sites.build as pharmacy_build

# school ID -> its VIRTUAL in the characteristics
CHARACTERISTICS = {'1': 'Full Virtual', '3': 'Supplemental Virtual'}


def fake_characteristics(where, base):
    """The rows of CHARACTERISTICS that where asks for."""
    if where == build.ONLINE_ONLY:
        return [{build.SCHOOL_ID: school}
                for school, virtual in CHARACTERISTICS.items()
                if virtual == 'Full Virtual']
    return [{build.SCHOOL_ID: school}
            for school in re.findall(r"'(\w+)'", where)
            if school in CHARACTERISTICS]


def test_the_online_schools(monkeypatch, tmp_path):
    """
    Those the characteristics say are online only, and of the schools that
    aren't in them yet, those with a word like "virtual" in their name. For
    a school in them, their word counts, whatever its name.
    """
    schools = [
        {build.SCHOOL_ID: '1', build.NCES_NAME: 'Lincoln Elementary'},
        {build.SCHOOL_ID: '2', build.NCES_NAME: 'Ohio Virtual Academy'},
        {build.SCHOOL_ID: '3', build.NCES_NAME: 'Online Learning Center'},
        {build.SCHOOL_ID: '4', build.NCES_NAME: 'Washington Middle'}]
    monkeypatch.setattr(build, 'school_rows', lambda: iter(schools))
    monkeypatch.setattr(build, '_characteristics', fake_characteristics)
    monkeypatch.setattr(build, 'ONLINE_SCHOOLS', tmp_path / 'online.csv')
    build.online_schools(tmp_path)
    with open(build.ONLINE_SCHOOLS, newline='', encoding=build.ENCODING) as f:
        assert [row[build.SCHOOL_ID] for row in csv.DictReader(f)] == [
            '1', '2']


def test_a_community_centre_in_two_answers_is_kept_once(monkeypatch,
                                                        tmp_path):
    """
    With the state of the first answer, its point or its center, and only
    the tags that the loader reads.
    """
    hall = {build.ELEMENT_TYPE: 'node', build.ELEMENT_ID: 1,
            pharmacy_build.OVERPASS_LAT: 41.5,
            pharmacy_build.OVERPASS_LON: -73.5,
            build.ELEMENT_TAGS: {build.NAME_TAG: 'Grange Hall',
                                 'operator': 'Grange'}}
    centre = {build.ELEMENT_TYPE: 'way', build.ELEMENT_ID: 2,
              pharmacy_build.OVERPASS_CENTER: {
                  pharmacy_build.OVERPASS_LAT: 41.2,
                  pharmacy_build.OVERPASS_LON: -73.2},
              build.ELEMENT_TAGS: {build.NAME_TAG: 'Town Center',
                                   build.ZIP_TAG: '06001'}}
    for code, elements in (('CT', [hall, centre]), ('NY', [hall])):
        path = tmp_path / f'osm_community_centres_{code}.json'
        path.write_text(
            json.dumps({pharmacy_build.OVERPASS_ELEMENTS: elements}),
            encoding=build.ENCODING)
    monkeypatch.setattr(build, 'read_covered_states', lambda: [
        {states_qry.CODE: 'CT'}, {states_qry.CODE: 'NY'}])
    monkeypatch.setattr(build, 'COMMUNITY_CENTRES', tmp_path / 'centres.json')
    build.community_centres(tmp_path)
    with open(build.COMMUNITY_CENTRES, encoding=build.ENCODING) as f:
        features = json.load(f)[build.FEATURES]
    assert [(feature[build.GEOMETRY][build.COORDINATES],
             feature[build.PROPERTIES]) for feature in features] == [
        ([-73.5, 41.5], {build.OSM_TYPE: 'node', build.OSM_ID: 1,
                         build.FOUND_IN: 'CT',
                         build.TAGS: {build.NAME_TAG: 'Grange Hall'}}),
        ([-73.2, 41.2], {build.OSM_TYPE: 'way', build.OSM_ID: 2,
                         build.FOUND_IN: 'CT',
                         build.TAGS: {build.NAME_TAG: 'Town Center',
                                      build.ZIP_TAG: '06001'}})]
