from backend.engine.benchmarks import load_benchmarks
from backend.engine.catalog import load_parts
from backend.engine.parts import CPU, GPU


def test_there_are_parts_of_every_kind():
    kinds = {part.kind for part in load_parts()}
    assert kinds == {"cpu", "motherboard", "ram", "gpu", "psu", "ssd"}


def test_every_cpu_and_gpu_has_benchmarks():
    bench = load_benchmarks()
    missing = [
        p.chip
        for p in load_parts()
        if (isinstance(p, CPU) and p.chip not in bench.cpu)
        or (isinstance(p, GPU) and p.chip not in bench.gpu)
    ]
    assert missing == []
