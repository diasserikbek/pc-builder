"""Relative performance numbers per CPU and GPU chip.

The numbers come from public reviews and are approximate. Each scale has its own
reference chip at 100, so only ratios on the same scale mean anything:
- CPU `gaming`: Ryzen 7 7800X3D = 100 (average FPS across games, GPU not limiting)
- CPU `multicore`: Core i7-14700K = 100 (all-core workloads such as compiling)
- GPU `perf`: RTX 5060 Ti 16GB = 100 (average FPS across games at 1440p)
"""

from functools import cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

BENCHMARKS_FILE = Path(__file__).parent / "benchmarks.json"


class CPUBenchmark(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gaming: int = Field(gt=0)
    multicore: int = Field(gt=0)


class GPUBenchmark(BaseModel):
    model_config = ConfigDict(extra="forbid")

    perf: int = Field(gt=0)


class Benchmarks(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cpu: dict[str, CPUBenchmark]  # chip name -> numbers
    gpu: dict[str, GPUBenchmark]


@cache
def load_benchmarks(path: Path = BENCHMARKS_FILE) -> Benchmarks:
    """Read the benchmark file once; later calls return the same object."""
    return Benchmarks.model_validate_json(path.read_text(encoding="utf-8"))
