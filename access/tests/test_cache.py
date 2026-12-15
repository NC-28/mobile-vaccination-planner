from unittest.mock import patch

from access import cache, coverage
from access.baseline import underserved_areas
from access.coverage import cached_coverage_matrix


def test_put_and_get():
    cache.put("k", {"c1": {"a1"}})
    assert cache.get("k") == {"c1": {"a1"}}


def test_missing_key_is_none():
    assert cache.get("nope") is None


def test_clear_empties_cache():
    cache.put("k", 1)
    cache.clear()
    assert cache.size() == 0


def test_cache_does_not_grow_forever():
    """And it always has the newest value."""
    for key in range(2 * cache.MAX_ENTRIES):
        cache.put(key, key)
        assert cache.size() <= cache.MAX_ENTRIES
        assert cache.get(key) == key


def test_second_call_uses_cache(areas, providers, candidates):
    under = underserved_areas(areas, providers, 5)
    with patch("access.coverage.coverage_matrix",
               wraps=coverage.coverage_matrix) as spy:
        first = cached_coverage_matrix(candidates, under, 5)
        second = cached_coverage_matrix(candidates, under, 5)
    assert spy.call_count == 1
    assert first == second


def test_new_radius_is_new_entry(areas, providers, candidates):
    under = underserved_areas(areas, providers, 5)
    cached_coverage_matrix(candidates, under, 5)
    cached_coverage_matrix(candidates, under, 8)
    assert cache.size() == 2


def test_changing_result_does_not_change_cache(areas, providers, candidates):
    under = underserved_areas(areas, providers, 5)
    first = cached_coverage_matrix(candidates, under, 5)
    first["c1"].clear()
    again = cached_coverage_matrix(candidates, under, 5)
    assert again["c1"] == {"a4", "a5"}
