from access.geo import distance_km


def in_range(location, provider, radius_km):
    """True if a provider is ACTIVE and within radius_km of a location."""
    return (provider.get("active", True)
            and distance_km(location, provider["location"]) <= radius_km)


def providers_in_range(location, providers, radius_km):
    """Ids of ACTIVE providers within radius_km of a location."""
    return [p["id"] for p in providers if in_range(location, p, radius_km)]


def area_has_access(area, providers, radius_km):
    """True if an active provider is within the radius of the area.

    Stops at the first one: big counties have thousands.
    """
    return any(in_range(area["location"], p, radius_km) for p in providers)


def underserved_areas(areas, providers, radius_km):
    """Areas with no active provider within the radius."""
    return [a for a in areas
            if not area_has_access(a, providers, radius_km)]


def baseline_coverage(areas, providers, radius_km):
    """Population and percent covered by existing providers."""
    total = sum(a["population"] for a in areas)
    served = sum(a["population"] for a in areas
                 if area_has_access(a, providers, radius_km))
    return {
        "total_population": total,
        "covered_population": served,
        "coverage_pct": round(100 * served / total, 2) if total else 0.0,
    }


def area_access(area, providers, radius_km):
    """Access report for one area: who is in range."""
    ids = providers_in_range(area["location"], providers, radius_km)
    return {
        "area_id": area["id"],
        "has_access": len(ids) > 0,
        "providers_in_range": ids,
        "radius_km": radius_km,
    }


def nearest_provider(area, providers):
    """The closest active provider to an area, with its distance."""
    best = None
    for p in providers:
        if not p.get("active", True):
            continue
        d = distance_km(area["location"], p["location"])
        if best is None or d < best["distance_km"]:
            best = {"provider_id": p["id"], "distance_km": round(d, 3)}
    return best
