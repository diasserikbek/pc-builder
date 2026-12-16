import pytest

from backend.engine.compatibility import check_build
from backend.engine.optimizer import (
    build_price,
    group_by_kind,
    optimize,
    optimize_fast,
    prune_dominated,
    ssd_dominates,
)
from backend.engine.scoring import score_build


@pytest.fixture
def part_list(parts):
    """The fixture parts as one mixed list, the way optimize() receives them."""
    return list(parts.values())


def test_group_by_kind_counts(part_list):
    by_kind = group_by_kind(part_list)
    counts = {kind: len(items) for kind, items in by_kind.items()}
    assert counts == {"cpu": 6, "motherboard": 6, "ram": 6, "gpu": 6, "psu": 5, "ssd": 6}


def test_build_price_adds_every_part(good_build):
    # 95,000 + 75,000 + 50,000 + 30,000 + 35,000; no GPU
    assert build_price(good_build) == 285_000


def test_office_build_for_250k(part_list):
    build = optimize(part_list, 250_000, "office")
    assert build.cpu.chip == "Core i5-14400"
    assert build.gpu is None
    assert build_price(build) == 222_230


def test_gaming_build_for_300k(part_list):
    build = optimize(part_list, 300_000, "gaming_gpu_heavy")
    assert build.cpu.chip == "Ryzen 5 5600"
    assert build.gpu.chip == "RX 7600"
    assert build_price(build) == 289_000


def test_impossible_budget_gives_none(part_list):
    assert optimize(part_list, 150_000, "gaming_gpu_heavy") is None


def test_gaming_never_returns_a_pc_without_a_graphics_card(part_list):
    # An office PC fits in 225k, but the cheapest gaming PC costs 234,230.
    assert optimize(part_list, 225_000, "office") is not None
    assert optimize(part_list, 225_000, "gaming_gpu_heavy") is None


@pytest.mark.parametrize("profile", ["gaming_gpu_heavy", "gaming_cpu_heavy", "office"])
@pytest.mark.parametrize("budget", [250_000, 400_000, 600_000, 900_000])
def test_result_is_compatible_and_within_budget(part_list, budget, profile):
    build = optimize(part_list, budget, profile)
    if build is None:
        return  # nothing fits; covered by other tests
    assert check_build(build) == []
    assert build_price(build) <= budget


def test_bigger_budget_never_gives_a_worse_build(part_list):
    scores = []
    for budget in range(300_000, 1_000_001, 100_000):
        build = optimize(part_list, budget, "gaming_gpu_heavy")
        scores.append(score_build(build, "gaming_gpu_heavy"))
    assert scores == sorted(scores)


def test_on_equal_scores_the_cheaper_part_wins(part_list, parts):
    # Same chip as the RX 7600, so the same score, but 50,000 more expensive.
    pricey = parts["Sapphire PULSE Radeon RX 7600 8GB"].model_copy(
        update={"name": "Overpriced RX 7600", "price_kzt": 190_000}
    )
    build = optimize([*part_list, pricey], 400_000, "gaming_gpu_heavy")
    assert build.gpu.name != "Overpriced RX 7600"


@pytest.mark.parametrize("profile", ["gaming_gpu_heavy", "gaming_cpu_heavy", "office"])
@pytest.mark.parametrize("budget", range(200_000, 1_200_001, 50_000))
def test_optimize_fast_matches_brute_force(part_list, budget, profile):
    slow = optimize(part_list, budget, profile)
    fast = optimize_fast(part_list, budget, profile)

    if slow is None:
        assert fast is None
        return

    assert fast is not None
    assert score_build(fast, profile) == score_build(slow, profile)
    assert build_price(fast) == build_price(slow)


def test_prune_keeps_exactly_one_of_identical_parts(parts):
    # Two identical SSDs (same price and specs) dominate each other. Pruning must
    # keep one of them, the earlier in the list, and never drop both.
    original = parts["Kingston NV3 1TB"]
    twin = original.model_copy(update={"name": "Twin"})

    assert prune_dominated([original, twin], ssd_dominates) == [original]
    assert prune_dominated([twin, original], ssd_dominates) == [twin]
