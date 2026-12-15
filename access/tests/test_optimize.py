import pytest

from access.optimizer import optimize


def test_example_scenario(campaign, areas, providers, candidates):
    result = optimize(campaign, areas, providers, candidates)
    sites = result["selected_sites"]
    assert [s["site_id"] for s in sites] == ["c1", "c3"]
    assert [s["doses"] for s in sites] == [3000, 500]
    assert result["metrics"]["post_coverage_pct"] == 87.5
    assert result["metrics"]["additional_population"] == 9500


def test_no_double_counting(campaign, areas, providers, candidates):
    campaign["max_sites"] = 3
    sites = optimize(campaign, areas, providers, candidates)["selected_sites"]
    by_id = {s["site_id"]: s for s in sites}
    assert by_id["c2"]["new_area_ids"] == ["a6"]
    assert by_id["c2"]["doses"] == 2000


@pytest.mark.parametrize("mobile_units", [1, 2, 10])
def test_units_share_the_sites(campaign, areas, providers, candidates,
                               mobile_units):
    """However many there are, max_sites sets how many sites are picked."""
    campaign["max_sites"] = 3
    campaign["mobile_units"] = mobile_units
    sites = optimize(campaign, areas, providers, candidates)["selected_sites"]
    assert [s["site_id"] for s in sites] == ["c1", "c3", "c2"]


def test_a_site_with_no_capacity_is_left_out(campaign, areas, providers,
                                             candidates):
    """It doesn't use up one of max_sites, or cover any areas."""
    full, others = candidates[0], candidates[1:]   # c1 is the best site
    full["capacity"] = 0
    assert (optimize(campaign, areas, providers, candidates)
            == optimize(campaign, areas, providers, others))
