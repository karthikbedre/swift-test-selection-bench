"""The paired test in scripts/stats.py against values from the normal approximation (with continuity
correction) that R's wilcox.test(exact = FALSE) reports."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("stats", Path(__file__).resolve().parents[1] / "scripts" / "stats.py")
stats = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stats)


def test_all_positive():
    p, r, n = stats.wilcoxon([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    assert n == 10 and r == 1.0 and abs(p - 0.005922) < 1e-5


def test_balanced_signs():
    p, r, n = stats.wilcoxon([-1, 2, -3, 4, -5, 6, -7, 8, -9, 10])
    assert abs(p - 0.8385) < 1e-3 and abs(r - 5 / 55) < 1e-9


def test_zeros_are_dropped_and_no_difference_is_p_one():
    assert stats.wilcoxon([0, 0, 0]) == (1.0, 0.0, 0)
    assert stats.wilcoxon([0, 1, 1, -1])[2] == 3
