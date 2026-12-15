"""
The order in which a mobile unit visits its sites.
"""
from geo.distance import distance_km


def order_sites(start, sites):
    """
    Return the ids of sites in the order to visit them: always the nearest
    one left, beginning from start. Of equally near ones, the first listed.
    start is a GeoJSON point, and sites has the point of each site by its id.
    """
    remaining = dict(sites)
    current = start
    route = []
    while remaining:
        nearest = min(remaining, key=lambda site_id: distance_km(
            current, remaining[site_id]))
        route.append(nearest)
        current = remaining.pop(nearest)
    return route
