"""Input checks for the access and optimization module."""
from geo.distance import MAX_DISTANCE_KM

DEFAULT_RADIUS_KM = 5  # for a service radius nobody gave


class OptimizationError(ValueError):
    """Raised when the input to the optimizer is wrong.

    For example, a radius that is text instead of a number, or a negative
    number of doses. It is a ValueError, so the API can answer 400.
    """


def is_number(val):
    """True for an int or float (not a bool)."""
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def is_whole(val):
    """True for an int (not a bool)."""
    return isinstance(val, int) and not isinstance(val, bool)


def check_radius(radius_km):
    """Raise OptimizationError if a service radius is bad."""
    if not is_number(radius_km) or not 0 < radius_km <= MAX_DISTANCE_KM:
        raise OptimizationError("radius_km must be a number above 0, up to "
                                f"{MAX_DISTANCE_KM:.0f}.")


def check_count(name, count):
    """Raise OptimizationError if a limit is not a whole number >= 0."""
    if not is_whole(count) or count < 0:
        raise OptimizationError(
            f"{name} must be a whole number >= 0: {count!r}")


def check_valid_campaign(radius_km, max_sites, available_doses, mobile_units):
    """Raise OptimizationError if the campaign settings are bad."""
    check_radius(radius_km)
    check_count("max_sites", max_sites)
    check_count("available_doses", available_doses)
    check_count("mobile_units", mobile_units)
    return True
