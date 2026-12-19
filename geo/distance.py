"""
Distances between GeoJSON points, in kilometers, and conversion to the
meters MongoDB's geo queries use.
"""
import bisect
import math

from geo.points import to_lat_lon

# MongoDB's Earth radius, so distances here match its geo queries.
EARTH_RADIUS_KM = 6378.1

MAX_DISTANCE_KM = math.pi * EARTH_RADIUS_KM  # halfway round the Earth

METERS_PER_KM = 1000


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km between two latitude/longitude pairs."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = (math.sin(dp / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2)
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def distance_km(point_a, point_b):
    """Distance in km between two GeoJSON points."""
    lat1, lon1 = to_lat_lon(point_a)
    lat2, lon2 = to_lat_lon(point_b)
    return haversine_km(lat1, lon1, lat2, lon2)


def km_to_meters(km):
    """Convert km to meters, the unit MongoDB's geo queries take."""
    return km * METERS_PER_KM


def latitude(point):
    """The latitude of a GeoJSON point, to sort points for nearest()."""
    return to_lat_lon(point)[0]


def nearest(point, points):
    """
    Return the index of the one of points nearest to point, or None if there
    are none. points are GeoJSON points sorted by latitude: it searches
    outwards from point's, and stops once the latitude alone is further
    away than the nearest found.
    """
    lat, lon = to_lat_lon(point)
    middle = bisect.bisect(points, lat, key=latitude)
    found, found_km = None, math.inf
    for side in (range(middle, len(points)), range(middle - 1, -1, -1)):
        for index in side:
            other_lat, other_lon = to_lat_lon(points[index])
            if haversine_km(lat, lon, other_lat, lon) > found_km:
                break
            km = haversine_km(lat, lon, other_lat, other_lon)
            if km < found_km:
                found, found_km = index, km
    return found


def within_km(point, points, km):
    """Whether point is within km of one of points."""
    return any(distance_km(point, other) <= km for other in points)
