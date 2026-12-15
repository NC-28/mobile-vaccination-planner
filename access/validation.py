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


def check_valid_campaign(radius_km, max_sites, available_doses):
    """Raise OptimizationError if the campaign settings are bad."""
    if not is_number(radius_km) or not 0 < radius_km <= MAX_DISTANCE_KM:
        raise OptimizationError("radius_km must be a number above 0, up to "
                                f"{MAX_DISTANCE_KM:.0f}.")
    if not is_whole(max_sites) or max_sites < 0:
        raise OptimizationError("max_sites must be a whole number >= 0.")
    if not is_whole(available_doses) or available_doses < 0:
        raise OptimizationError(
            "available_doses must be a whole number >= 0.")
    return True
