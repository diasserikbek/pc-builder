import pytest

from backend.engine.scoring import ram_factor, score_build, ssd_factor

# good_build (from conftest.py): Ryzen 5 7600, 2x16 GB DDR5, 1 TB SSD, no GPU.


def with_gpu(build, parts, gpu_name):
    return build.model_copy(update={"gpu": parts[gpu_name]})


def with_ram(build, modules, gb_each):
    ram = build.ram.model_copy(update={"modules": modules, "capacity_per_module_gb": gb_each})
    return build.model_copy(update={"ram": ram})


# --- CPU and GPU performance ------------------------------------------------


def test_known_score_for_a_simple_gaming_build(good_build, parts):
    build = with_gpu(good_build, parts, "Sapphire PULSE Radeon RX 7600 8GB")
    # 70 ** 0.7 * 80 ** 0.3
    assert score_build(build, "gaming_gpu_heavy") == pytest.approx(72.9, abs=0.1)


def test_faster_gpu_scores_higher_for_gaming(good_build, parts):
    slow = with_gpu(good_build, parts, "Sapphire PULSE Radeon RX 7600 8GB")
    fast = with_gpu(good_build, parts, "Sapphire PULSE Radeon RX 7800 XT 16GB")
    assert score_build(fast, "gaming_gpu_heavy") > score_build(slow, "gaming_gpu_heavy")


def test_gaming_build_without_a_gpu_scores_zero(good_build):
    assert score_build(good_build, "gaming_gpu_heavy") == 0
    assert score_build(good_build, "gaming_cpu_heavy") == 0


def test_office_ignores_the_gpu(good_build, parts):
    with_card = with_gpu(good_build, parts, "GIGABYTE GeForce RTX 5070 Ti WINDFORCE OC 16G")
    assert score_build(with_card, "office") == score_build(good_build, "office")


def test_office_and_gaming_prefer_different_cpus(good_build, parts):
    base = with_gpu(good_build, parts, "Sapphire PULSE Radeon RX 7600 8GB")
    x3d = base.model_copy(update={"cpu": parts["AMD Ryzen 7 7800X3D"]})
    i7 = base.model_copy(update={"cpu": parts["Intel Core i7-14700K"]})

    assert score_build(i7, "office") > score_build(x3d, "office")
    assert score_build(x3d, "gaming_cpu_heavy") > score_build(i7, "gaming_cpu_heavy")


def test_profile_decides_between_unbalanced_and_balanced_builds(good_build, parts):
    # Unbalanced: top GPU, cheapest CPU. Balanced: good GPU, top gaming CPU.
    unbalanced = good_build.model_copy(
        update={
            "cpu": parts["AMD Ryzen 5 5600"],
            "gpu": parts["GIGABYTE GeForce RTX 5070 Ti WINDFORCE OC 16G"],
        }
    )
    balanced = good_build.model_copy(
        update={
            "cpu": parts["AMD Ryzen 7 7800X3D"],
            "gpu": parts["Sapphire PULSE Radeon RX 7800 XT 16GB"],
        }
    )
    assert score_build(unbalanced, "gaming_gpu_heavy") > score_build(balanced, "gaming_gpu_heavy")
    assert score_build(balanced, "gaming_cpu_heavy") > score_build(unbalanced, "gaming_cpu_heavy")


def test_unknown_chip_is_an_error(good_build):
    cpu = good_build.cpu.model_copy(update={"chip": "Ryzen 9 9999X"})
    with pytest.raises(ValueError, match="Ryzen 9 9999X"):
        score_build(good_build.model_copy(update={"cpu": cpu}), "office")


# --- RAM factor --------------------------------------------------------------


@pytest.mark.parametrize(
    ("modules", "gb_each", "enough_gb", "heavy_multitasking", "expected"),
    [
        (2, 16, 32, False, 1.0),  # exactly enough
        (2, 32, 32, False, 1.0),  # more than enough: no bonus
        (2, 8, 32, False, 0.9),  # 16 GB: one step below
        (1, 8, 32, False, 0.6),  # 8 GB: two steps below
        (1, 4, 32, False, 0.6),  # 4 GB: below every step
        (2, 16, 32, True, 0.9),  # multitasking needs 64 GB
        (2, 32, 32, True, 1.0),
        (1, 8, 16, False, 0.9),  # office with 8 GB
        (2, 24, 32, False, 1.0),  # 48 GB counts as 32
        (2, 12, 32, False, 0.9),  # 24 GB counts as 16
    ],
)
def test_ram_factor(good_build, modules, gb_each, enough_gb, heavy_multitasking, expected):
    build = with_ram(good_build, modules, gb_each)
    assert ram_factor(build, enough_gb, heavy_multitasking) == expected


def test_too_little_ram_lowers_the_score(good_build, parts):
    build = with_gpu(good_build, parts, "Sapphire PULSE Radeon RX 7600 8GB")
    full = score_build(build, "gaming_gpu_heavy")
    assert score_build(with_ram(build, 2, 8), "gaming_gpu_heavy") == pytest.approx(full * 0.9)


def test_heavy_multitasking_needs_more_ram(good_build):
    # 32 GB is enough for office work, and still enough with multitasking.
    assert score_build(good_build, "office", heavy_multitasking=True) == score_build(
        good_build, "office"
    )
    # 16 GB is enough for office work, but not with multitasking.
    small = with_ram(good_build, 2, 8)
    assert score_build(small, "office", heavy_multitasking=True) < score_build(small, "office")


# --- SSD factor ----------------------------------------------------------------


def test_500gb_ssd_is_enough_for_office_but_not_gaming(good_build, parts):
    build = good_build.model_copy(update={"ssd": parts["Crucial P3 500GB"]})
    assert ssd_factor(build, 500) == 1.0
    assert ssd_factor(build, 1000) == 0.9


def test_bigger_ssd_gets_no_bonus(good_build, parts):
    build = good_build.model_copy(update={"ssd": parts["WD Black SN850X 2TB"]})
    assert ssd_factor(build, 1000) == 1.0
