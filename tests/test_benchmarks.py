from backend.engine.benchmarks import load_benchmarks
from backend.engine.parts import CPU, GPU


def test_every_fixture_cpu_and_gpu_has_benchmarks(parts):
    bench = load_benchmarks()
    missing = [
        p.chip
        for p in parts.values()
        if (isinstance(p, CPU) and p.chip not in bench.cpu)
        or (isinstance(p, GPU) and p.chip not in bench.gpu)
    ]
    assert missing == []


def test_reference_chips_are_100():
    bench = load_benchmarks()
    assert bench.cpu["Ryzen 7 7800X3D"].gaming == 100
    assert bench.cpu["Core i7-14700K"].multicore == 100
    assert bench.gpu["RTX 5060 Ti 16GB"].perf == 100


def test_gaming_and_multicore_rank_cpus_differently():
    cpu = load_benchmarks().cpu
    # The 7800X3D's large cache wins in games; the 14700K's 20 cores win at all-core work.
    assert cpu["Ryzen 7 7800X3D"].gaming > cpu["Core i7-14700K"].gaming
    assert cpu["Core i7-14700K"].multicore > cpu["Ryzen 7 7800X3D"].multicore


def test_same_vram_does_not_mean_same_speed():
    gpu = load_benchmarks().gpu
    # Both have 16 GB of VRAM.
    assert gpu["RX 7800 XT"].perf > gpu["RTX 5060 Ti 16GB"].perf
