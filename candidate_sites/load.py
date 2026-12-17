#!/usr/bin/env python3
"""
Load candidate sites into the candidate_sites collection.

raw_data/ holds the source files with their content kept exactly as
downloaded, but for most tags of the community centres; README.md records
where each one came from. A site's county is
the one its source names. Where the source names none, or names a county
with no area within MAX_KM_FROM_COUNTY of the building (a wrong label), it is
the county of the nearest census tract. Buildings without a name are skipped
and counted. The sites that people added stay as they are.

Run from the repo root: python -m candidate_sites.load
"""
import bisect
import collections
import json
import math
import os

import areas.query as areas_qry
import candidate_sites.query as qry
import counties.query as counties_qry
import data.db_connect as dbc
import states.query as states_qry
from areas.load import read_areas
from counties.load import read_counties
from geo.distance import distance_km, haversine_km
from geo.points import make_point, to_lat_lon
from counties.query import MAX_KM_FROM_COUNTY
from security.owners import owned_by
from states.load import read_states
from vaccination_sites.load import county_key as listing_county_key

RAW_DATA = os.path.join(os.path.dirname(__file__), 'raw_data')
ENCODING = 'utf-8'

# Raw files, by name, so that a missing one is an error: the load would delete
# its sites otherwise.
NYSED_FILES = {'nysed_libraries.geojson': qry.LIBRARY,
               'nysed_colleges.geojson': qry.COLLEGE,
               'nysed_public_schools_1.geojson': qry.SCHOOL,
               'nysed_public_schools_2.geojson': qry.SCHOOL,
               'nysed_public_schools_3.geojson': qry.SCHOOL}
USGS_TOWN_HALLS = 'usgs_townhalls.geojson'
OSM_COMMUNITY_CENTRES = 'osm_community_centres.geojson'

# GeoJSON
FEATURES = 'features'
GEOMETRY = 'geometry'
COORDINATES = 'coordinates'
PROPERTIES = 'properties'

# NYS Education Department fields
NYSED_NAME = 'LEGAL_NAME'
NYSED_STREET = 'PHYSADDRLINE1'
NYSED_CITY = 'PHYSCITY'
NYSED_STATE = 'PHYSICALSTATE'
NYSED_ZIP = 'PHYSZIPCD5'
NYSED_COUNTY = 'COUNTY_DESC'
NOT_A_COUNTY = 'NYC CENTRAL OFFICE'  # a COUNTY_DESC that names no county
SAINT, ST = 'SAINT ', 'ST '  # NYSED's 'SAINT LAWRENCE' is Census' St.

# USGS fields, which the service returns in lowercase
USGS_NAME = 'name'
USGS_STREET = 'address'
USGS_CITY = 'city'
USGS_STATE = 'state'
USGS_ZIP = 'zipcode'

# OpenStreetMap tags
OSM_TAGS = 'tags'
OSM_NAME = 'name'
OSM_HOUSE_NUMBER = 'addr:housenumber'
OSM_STREET = 'addr:street'
OSM_CITY = 'addr:city'
OSM_STATE = 'addr:state'
OSM_ZIP = 'addr:postcode'

# Why a building is skipped
NO_NAME = 'no name'

# One building from a raw file. state and county are the codes and names
# the source gives; county is None when it gives none.
Building = collections.namedtuple(
    'Building', ['site_type', 'name', 'address', 'state', 'county',
                 'location'])


def read_buildings():
    """Return a Building for every feature in the raw files."""
    buildings = []
    for file_name, site_type in NYSED_FILES.items():
        for props, location in _features(file_name):
            county = props[NYSED_COUNTY]
            buildings.append(Building(
                site_type, props[NYSED_NAME],
                _address(props[NYSED_STREET], props[NYSED_CITY],
                         props[NYSED_STATE], props[NYSED_ZIP]),
                props[NYSED_STATE],
                None if county == NOT_A_COUNTY else county, location))
    for props, location in _features(USGS_TOWN_HALLS):
        buildings.append(Building(
            qry.TOWN_HALL, props[USGS_NAME],
            _address(props[USGS_STREET], props[USGS_CITY],
                     props[USGS_STATE], props[USGS_ZIP]),
            props[USGS_STATE], None, location))
    for props, location in _features(OSM_COMMUNITY_CENTRES):
        tags = props[OSM_TAGS]
        street = ' '.join(filter(None, [tags.get(OSM_HOUSE_NUMBER),
                                        tags.get(OSM_STREET)]))
        buildings.append(Building(
            qry.COMMUNITY_CENTER, tags.get(OSM_NAME),
            _address(street, tags.get(OSM_CITY), tags.get(OSM_STATE),
                     tags.get(OSM_ZIP)),
            tags.get(OSM_STATE), None, location))
    return buildings


def _features(file_name):
    """Yield (properties, location) for each feature in a file."""
    with open(os.path.join(RAW_DATA, file_name), encoding=ENCODING) as file:
        for feature in json.load(file)[FEATURES]:
            lon, lat = feature[GEOMETRY][COORDINATES]
            yield feature[PROPERTIES], make_point(lat, lon)


def _address(street, city, state, zip_code):
    """'street, city, state zip', leaving out any part the source lacks."""
    region = ' '.join(filter(None, [state, zip_code]))
    return ', '.join(filter(None, [street, city, region]))


def county_key(name):
    """Match 'SAINT LAWRENCE' (NYSED) with 'St. Lawrence' (Census)."""
    return listing_county_key(name.upper().replace(SAINT, ST))


def read_candidates():
    """
    Return (sites, skipped): a document for each usable building, and a
    (reason, building) pair for each skipped one.
    Raises ValueError for a source county that matches no Census county.
    """
    state_fips = {s[states_qry.CODE]: s[dbc.MONGO_ID] for s in read_states()}
    counties = {c[dbc.MONGO_ID]: c for c in read_counties()}
    by_name = {(c[counties_qry.STATE_FIPS], county_key(c[counties_qry.NAME])):
               c for c in counties.values()}
    tracts = sorted(read_areas(), key=_latitude)
    area_points = collections.defaultdict(list)  # county FIPS -> points
    for tract in tracts:
        area_points[tract[areas_qry.COUNTY_FIPS]].append(tract[dbc.LOCATION])

    sites, skipped = [], []
    for building in read_buildings():
        if not building.name:
            skipped.append((NO_NAME, building))
            continue
        county = None
        if building.county:
            key = (state_fips[building.state], county_key(building.county))
            if key not in by_name:
                raise ValueError(f'No Census county for {building}')
            county = by_name[key]
        if not county or not _in_reach(building.location,
                                       area_points[county[dbc.MONGO_ID]]):
            county = counties[_nearest_tract(building.location, tracts)
                              [areas_qry.COUNTY_FIPS]]
        sites.append({
            qry.NAME: building.name,
            qry.ADDRESS: building.address,
            qry.SITE_TYPE: building.site_type,
            qry.STATE_FIPS: county[counties_qry.STATE_FIPS],
            qry.COUNTY_FIPS: county[dbc.MONGO_ID],
            dbc.LOCATION: building.location,
            qry.CAPACITY: qry.DEFAULT_CAPACITY,
        })
    return sites, skipped


def _in_reach(location, points):
    """Whether location is within MAX_KM_FROM_COUNTY of one of points."""
    return any(distance_km(location, point) <= MAX_KM_FROM_COUNTY
               for point in points)


def _nearest_tract(location, tracts):
    """
    tracts are sorted by latitude. Search outwards from location's, and stop
    once the latitude alone is further away than the nearest found.
    """
    lat, lon = to_lat_lon(location)
    middle = bisect.bisect(tracts, lat, key=_latitude)
    nearest, nearest_km = None, math.inf
    for side in (tracts[middle:], reversed(tracts[:middle])):
        for tract in side:
            if haversine_km(lat, lon, _latitude(tract), lon) > nearest_km:
                break
            km = distance_km(location, tract[dbc.LOCATION])
            if km < nearest_km:
                nearest, nearest_km = tract, km
    return nearest


def _latitude(tract):
    return to_lat_lon(tract[dbc.LOCATION])[0]


def load_candidates(db=dbc.SE_DB):
    """
    Make the sites in the candidate_sites collection that nobody owns the
    same as the usable buildings.
    Returns the skipped (reason, building) pairs.
    """
    sites, skipped = read_candidates()
    dbc.load_docs(qry.CANDIDATES_COLLECTION, sites, owned_by(None), db=db)
    return skipped


def main():
    for reason, n in collections.Counter(
            r for r, _ in load_candidates()).items():
        print(f'Skipped {n}: {reason}')


if __name__ == '__main__':
    main()
