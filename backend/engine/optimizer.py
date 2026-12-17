from collections.abc import Callable
from itertools import product

from backend.engine.benchmarks import load_benchmarks
from backend.engine.compatibility import check_build
from backend.engine.parts import GPU, PSU, SSD, AnyPart, Build
from backend.engine.scoring import Profile, score_build


def psu_dominates(a: PSU, b: PSU) -> bool:
    """True if PSU a is never a worse choice than PSU b.

    a must cost no more, give at least as many watts and PCIe connectors, and
    have 12VHPWR whenever b has it. The PSU does not affect the score, so only
    price and compatibility matter.
    """
    return (
        a.price_kzt <= b.price_kzt
        and a.wattage_w >= b.wattage_w
        and a.pcie_8pin_connectors >= b.pcie_8pin_connectors
        and (a.has_12vhpwr or not b.has_12vhpwr)
    )


def ssd_dominates(a: SSD, b: SSD) -> bool:
    """True if SSD a is never a worse choice than SSD b.

    a must cost no more, have at least as much capacity (the score uses it),
    and have the same interface and form factor, so it fits the same slot.
    Only fields that affect the score or compatibility are compared: PCIe
    generation is ignored because the score ignores it. Update this if
    scoring changes.
    """
    return (
        a.price_kzt <= b.price_kzt
        and a.capacity_gb >= b.capacity_gb
        and a.interface == b.interface
        and a.form_factor == b.form_factor
    )


def gpu_dominates(a: GPU, b: GPU) -> bool:
    """True if GPU a is never a worse choice than GPU b.

    a must cost no more, be at least as fast (benchmark perf of its chip), and
    be no harder to power: no more watts, no higher recommended PSU, no more
    PCIe connectors, and need 12VHPWR only if b does. VRAM is ignored because
    the score ignores it. Update this if scoring changes.
    """
    benchmarks = load_benchmarks()
    return (
        a.price_kzt <= b.price_kzt
        and benchmarks.gpu[a.chip].perf >= benchmarks.gpu[b.chip].perf
        and a.power_w <= b.power_w
        and a.recommended_psu_w <= b.recommended_psu_w
        and a.pcie_8pin_connectors <= b.pcie_8pin_connectors
        and (not a.needs_12vhpwr or b.needs_12vhpwr)
    )


def prune_dominated(
    parts: list[AnyPart],
    dominates: Callable[[AnyPart, AnyPart], bool],
) -> list[AnyPart]:
    """The parts that no other part dominates, in their original order.

    If two parts dominate each other (they are equally good, e.g. the same SSD
    from two shops at the same price), the one earlier in the list is kept.
    """
    kept = []
    for i, b in enumerate(parts):
        dominated = False
        for j, a in enumerate(parts):
            if a is b or not dominates(a, b):
                continue
            strictly_better = not dominates(b, a)
            if strictly_better or j < i:
                dominated = True
                break
        if not dominated:
            kept.append(b)
    return kept


def optimize_fast(
    parts: list[AnyPart], budget_kzt: int, profile: Profile, heavy_multitasking: bool = False):
    by_kind = group_by_kind(parts)
    by_kind["psu"] = prune_dominated(by_kind["psu"], psu_dominates)
    by_kind["ssd"] = prune_dominated(by_kind["ssd"], ssd_dominates)
    by_kind["gpu"] = prune_dominated(by_kind["gpu"], gpu_dominates)
    best_build, best_score, best_price = None, 0.0, 0

    for cpu in by_kind["cpu"]:
        for motherboard in by_kind["motherboard"]:
            if cpu.socket != motherboard.socket:
                continue
            for ram in by_kind["ram"]:
                if ram.memory_type != motherboard.memory_type:
                    continue
                for gpu, psu, ssd in product(
                    by_kind["gpu"] + [None],
                    by_kind["psu"],
                    by_kind["ssd"],
                ):
                    price = (
                        cpu.price_kzt
                        + ram.price_kzt
                        + motherboard.price_kzt
                        + psu.price_kzt
                        + ssd.price_kzt
                        + (gpu.price_kzt if gpu is not None else 0)
                    )
                    if price > budget_kzt:
                        continue

                    build = Build(
                        cpu=cpu,
                        gpu=gpu,
                        ram=ram,
                        motherboard=motherboard,
                        psu=psu,
                        ssd=ssd,
                    )
                    if check_build(build):
                        continue

                    score = score_build(build, profile, heavy_multitasking)
                    if score <= 0:
                        continue
                    is_better = score > best_score or (score == best_score and price < best_price)
                    if best_build is None or is_better:
                        best_build, best_score, best_price = build, score, price
    return best_build


def group_by_kind(parts: list[AnyPart]) -> dict[str, list[AnyPart]]:
    """Split a mixed list of parts into {"cpu": [...], "gpu": [...], ...}."""
    by_kind: dict[str, list[AnyPart]] = {}
    for part in parts:
        kind = part.kind
        if kind not in by_kind:
            by_kind[kind] = []
        by_kind[kind].append(part)
    return by_kind


def build_price(build: Build) -> int:
    """Total price of the build in tenge. A build without a GPU pays nothing for one."""
    total = (
        build.cpu.price_kzt
        + build.motherboard.price_kzt
        + build.ram.price_kzt
        + build.psu.price_kzt
        + build.ssd.price_kzt
    )
    if build.gpu is not None:
        total += build.gpu.price_kzt
    return total


def optimize(
    parts: list[AnyPart],
    budget_kzt: int,
    profile: Profile,
    heavy_multitasking: bool = False,
) -> Build | None:
    """The highest-scoring compatible build within the budget, or None.

    Tries every combination of parts (brute force). On equal scores the cheaper
    build wins. A build that scores 0 (a gaming build without a GPU) is never
    returned: it is useless for that profile.
    """
    by_kind = group_by_kind(parts)

    best_build: Build | None = None
    best_score = 0.0
    best_price = 0

    for cpu, gpu, ram, motherboard, psu, ssd in product(
        by_kind["cpu"],
        by_kind["gpu"] + [None],  # None: no graphics card, the CPU's graphics are used
        by_kind["ram"],
        by_kind["motherboard"],
        by_kind["psu"],
        by_kind["ssd"],
    ):
        # 1. Price first: adding six numbers is much faster than the checks below,
        #    and most combinations are too expensive.
        price = (
            cpu.price_kzt
            + ram.price_kzt
            + motherboard.price_kzt
            + psu.price_kzt
            + ssd.price_kzt
            + (gpu.price_kzt if gpu is not None else 0)
        )
        if price > budget_kzt:
            continue

        # 2. Compatibility: skip builds with any problem.
        build = Build(cpu=cpu, gpu=gpu, ram=ram, motherboard=motherboard, psu=psu, ssd=ssd)
        if check_build(build):
            continue

        # 3. Score: keep the build if it beats the best so far.
        score = score_build(build, profile, heavy_multitasking)
        if score <= 0:
            continue
        is_better = score > best_score or (score == best_score and price < best_price)
        if best_build is None or is_better:
            best_build, best_score, best_price = build, score, price

    return best_build
