from access.baseline import baseline_coverage, underserved_areas
from access.coverage import cached_coverage_matrix
from access.validation import check_valid_campaign

# Field names other packages use too
CAMPAIGN_ID = "campaign_id"
SELECTED_SITES = "selected_sites"
SITE_ID = "site_id"
DOSES = "doses"
UNAVAILABLE_SITE_IDS = "unavailable_site_ids"
MOBILE_UNITS = "mobile_units"
MAX_SITES = "max_sites"
METRICS = "metrics"
DOSES_ALLOCATED = "doses_allocated"
DOSES_UNUSED = "doses_unused"


def marginal_gain(reach_ids, covered_ids, pop_by_area):
    """Population newly reached: reach minus what is already covered."""
    return sum(pop_by_area[a] for a in reach_ids - covered_ids)


def select_sites(matrix, pop_by_area, max_sites):
    """Greedy max coverage. Returns picks in selection order."""
    covered = set()
    remaining = dict(matrix)
    picks = []
    while remaining and len(picks) < max_sites:
        scored = [
            (-marginal_gain(ids, covered, pop_by_area), cid)
            for cid, ids in remaining.items()
        ]
        best_id = min(scored)[1]
        new_ids = remaining.pop(best_id) - covered
        gain = sum(pop_by_area[a] for a in new_ids)
        if gain <= 0:
            break
        picks.append({SITE_ID: best_id,
                      "new_area_ids": sorted(new_ids),
                      "gain": gain})
        covered |= new_ids
    return picks


def allocate_doses(picks, available_doses, capacity_by_site=None):
    """Each pick gets min(gain, capacity, doses left)."""
    capacity_by_site = capacity_by_site or {}
    left = available_doses
    allocated = []
    for p in picks:
        cap = capacity_by_site.get(p[SITE_ID], p["gain"])
        doses = min(p["gain"], cap, left)
        if doses <= 0:
            continue
        allocated.append({**p, DOSES: doses})
        left -= doses
    return allocated, left


def impact_metrics(baseline, allocated, available_doses, doses_left):
    """Coverage before and after the plan, plus dose totals."""
    total = baseline["total_population"]
    extra = sum(p["gain"] for p in allocated)
    after = baseline["covered_population"] + extra
    return {
        "baseline_coverage_pct": baseline["coverage_pct"],
        "post_coverage_pct": round(100 * after / total, 2) if total else 0.0,
        "additional_population": extra,
        DOSES_ALLOCATED: available_doses - doses_left,
        DOSES_UNUSED: doses_left,
        "sites_selected": len(allocated),
    }


def optimize(campaign, areas, providers, candidates):
    """Pick sites and doses for a campaign and report the impact."""
    radius = campaign.get("radius_km")
    doses = campaign.get("available_doses")
    units = campaign.get(MOBILE_UNITS)
    check_valid_campaign(radius, campaign.get(MAX_SITES), doses, units)
    under = underserved_areas(areas, providers, radius)
    matrix = cached_coverage_matrix(candidates, under, radius)
    caps = {c["id"]: c["capacity"] for c in candidates}
    blocked = set(campaign.get(UNAVAILABLE_SITE_IDS, []))
    # a site with no capacity would use up one of max_sites for nothing
    matrix = {cid: ids for cid, ids in matrix.items()
              if cid not in blocked and caps[cid]}
    pop = {a["id"]: a["population"] for a in under}
    # the units share the sites, so their number only matters if it's 0
    picks = select_sites(matrix, pop, campaign[MAX_SITES] if units else 0)
    allocated, left = allocate_doses(picks, doses, caps)
    baseline = baseline_coverage(areas, providers, radius)
    return {
        CAMPAIGN_ID: campaign.get("id"),
        SELECTED_SITES: allocated,
        METRICS: impact_metrics(baseline, allocated, doses, left),
    }


SIM_KEYS = ("available_doses", MOBILE_UNITS, MAX_SITES, "radius_km",
            UNAVAILABLE_SITE_IDS)


def simulate(campaign, areas, providers, candidates, changes):
    """Re-run optimize with changed constraints; inputs are not modified."""
    scenario = dict(campaign)
    scenario.update({k: v for k, v in changes.items() if k in SIM_KEYS})
    return optimize(scenario, areas, providers, candidates)
