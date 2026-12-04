from typing import Literal

from backend.engine.benchmarks import load_benchmarks
from backend.engine.parts import Build

Profile = Literal["gaming_gpu_heavy", "gaming_cpu_heavy", "office"]

# Settings for each profile. All the numbers to tune in week 4 are here.
PROFILES = {
    "gaming_gpu_heavy": {
        "gpu_weight": 0.7,
        "cpu_metric": "gaming",
        "ram_enough_gb": 32,
        "ssd_enough_gb": 1000,
    },
    "gaming_cpu_heavy": {
        "gpu_weight": 0.45,
        "cpu_metric": "gaming",
        "ram_enough_gb": 32,
        "ssd_enough_gb": 1000,
    },
    "office": {
        "gpu_weight": 0,
        "cpu_metric": "multicore",
        "ram_enough_gb": 16,
        "ssd_enough_gb": 500,
    },
}

RAM_STEPS = [8, 16, 32, 64]  # GB; "one step below enough" means one place to the left
RAM_ONE_STEP_BELOW = 0.9
RAM_TWO_OR_MORE_STEPS_BELOW = 0.6
SSD_BELOW_ENOUGH = 0.9


def ram_factor(build: Build, enough_gb: int, heavy_multitasking: bool = False) -> float:
    """1.0 when the build has enough RAM, lower for each step below. No bonus above."""
    total_gb = build.ram.modules * build.ram.capacity_per_module_gb

    enough_pos = RAM_STEPS.index(enough_gb)
    if heavy_multitasking:
        # One step more, but never past the last step.
        enough_pos = min(enough_pos + 1, len(RAM_STEPS) - 1)

    # Count the steps this RAM reaches, so amounts between steps (24, 48 GB)
    # count as the step below them. Under 8 GB, the position is -1.
    reached = 0
    for step in RAM_STEPS:
        if step <= total_gb:
            reached += 1
    ram_pos = reached - 1

    steps_below = enough_pos - ram_pos
    if steps_below <= 0:
        return 1.0
    if steps_below == 1:
        return RAM_ONE_STEP_BELOW
    return RAM_TWO_OR_MORE_STEPS_BELOW


def ssd_factor(build: Build, enough_gb: int) -> float:
    """1.0 when the SSD is big enough, lower otherwise. No bonus above."""
    if build.ssd.capacity_gb >= enough_gb:
        return 1.0
    return SSD_BELOW_ENOUGH


def score_build(build: Build, profile: Profile, heavy_multitasking: bool = False) -> float:
    """Return a score for the build, higher is better.

    The score is a weighted geometric mean of GPU and CPU performance,
    gpu ** w * cpu ** (1 - w), multiplied by the RAM and SSD factors. The
    profile sets w, which CPU number (gaming or multicore) is used, and how much
    RAM and storage is enough. A gaming build without a GPU scores 0; the office
    profile ignores the GPU. heavy_multitasking raises the RAM needed by one step.
    """
    settings = PROFILES[profile]
    benchmarks = load_benchmarks()

    cpu_bench = benchmarks.cpu.get(build.cpu.chip)
    if cpu_bench is None:
        raise ValueError(f"No benchmark data for CPU chip {build.cpu.chip}")
    if settings["cpu_metric"] == "gaming":
        cpu_score = cpu_bench.gaming
    else:
        cpu_score = cpu_bench.multicore

    if build.gpu is None:
        gpu_score = 0
    else:
        gpu_bench = benchmarks.gpu.get(build.gpu.chip)
        if gpu_bench is None:
            raise ValueError(f"No benchmark data for GPU chip {build.gpu.chip}")
        gpu_score = gpu_bench.perf

    gpu_weight = settings["gpu_weight"]
    performance = gpu_score**gpu_weight * cpu_score ** (1 - gpu_weight)
    return (
        performance
        * ram_factor(build, settings["ram_enough_gb"], heavy_multitasking)
        * ssd_factor(build, settings["ssd_enough_gb"])
    )
