"""
Rebuilds osm_community_centres.geojson from a Geofabrik New York extract.

Keeps every OpenStreetMap amenity=community_centre as one GeoJSON point:
a node's own location, or the centre of the bounding box of a way or
multipolygon relation (what Overpass `out center` gives). Of its tags, only
KEPT_TAGS stay, as they are: many others are email addresses and phone numbers.

Needs pyosmium (pip install osmium), which the project itself does not use.
Usage: python extract_community_centres.py <extract.osm.pbf> <output.geojson>
"""
import json
import sys

import osmium
from osmium.filter import IdFilter, TagFilter

COMMUNITY_CENTRE = ('amenity', 'community_centre')
WAY_MEMBER = 'w'
NODE = 'node'
WAY = 'way'
RELATION = 'relation'
ENCODING = 'utf-8'
WRITE = 'w'
COMPACT = (',', ':')
COORD_DECIMALS = 7

# The tags that candidate_sites/load.py reads
KEPT_TAGS = ('name', 'addr:housenumber', 'addr:street', 'addr:city',
             'addr:state', 'addr:postcode')

# GeoJSON
TYPE = 'type'
FEATURE_COLLECTION = 'FeatureCollection'
FEATURES = 'features'
FEATURE = 'Feature'
GEOMETRY = 'geometry'
POINT = 'Point'
COORDINATES = 'coordinates'
PROPERTIES = 'properties'
OSM_TYPE = 'osm_type'
OSM_ID = 'osm_id'
TAGS = 'tags'


def tags(obj):
    return {tag.k: tag.v for tag in obj.tags}


def read(pbf, entity, filt):
    return osmium.FileProcessor(pbf, entity).with_filter(filt)


def centre(refs, locations):
    lons, lats = zip(*(locations[ref] for ref in refs))
    return (min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2


def feature(osm_type, osm_id, osm_tags, point):
    return {TYPE: FEATURE,
            GEOMETRY: {TYPE: POINT,
                       COORDINATES: [round(c, COORD_DECIMALS) for c in point]},
            PROPERTIES: {OSM_TYPE: osm_type, OSM_ID: osm_id,
                         TAGS: {key: value for key, value in osm_tags.items()
                                if key in KEPT_TAGS}}}


def main(pbf, out):
    relations = {rel.id: (tags(rel), [m.ref for m in rel.members
                                      if m.type == WAY_MEMBER])
                 for rel in read(pbf, osmium.osm.RELATION,
                                 TagFilter(COMMUNITY_CENTRE))}
    ways = {way.id: (tags(way), [n.ref for n in way.nodes])
            for way in read(pbf, osmium.osm.WAY, TagFilter(COMMUNITY_CENTRE))}
    member_ids = {wid for _, wids in relations.values() for wid in wids}
    members = {way.id: [n.ref for n in way.nodes]
               for way in read(pbf, osmium.osm.WAY, IdFilter(member_ids))}
    nodes = {node.id: (tags(node), (node.location.lon, node.location.lat))
             for node in read(pbf, osmium.osm.NODE,
                              TagFilter(COMMUNITY_CENTRE))}
    needed = ({ref for _, refs in ways.values() for ref in refs}
              | {ref for refs in members.values() for ref in refs})
    locations = {node.id: (node.location.lon, node.location.lat)
                 for node in read(pbf, osmium.osm.NODE, IdFilter(needed))}

    found = [(NODE, nid, t, point) for nid, (t, point) in nodes.items()]
    found += [(WAY, wid, t, centre(refs, locations))
              for wid, (t, refs) in ways.items()]
    found += [(RELATION, rid, t,
               centre([ref for wid in wids for ref in members[wid]],
                      locations))
              for rid, (t, wids) in relations.items()]
    found.sort(key=lambda f: f[:2])
    with open(out, WRITE, encoding=ENCODING) as f:
        json.dump({TYPE: FEATURE_COLLECTION,
                   FEATURES: [feature(*f) for f in found]},
                  f, ensure_ascii=False, separators=COMPACT)


if __name__ == '__main__':
    main(*sys.argv[1:])
