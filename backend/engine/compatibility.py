import math
from collections.abc import Callable

from pydantic import BaseModel, ConfigDict

from backend.engine.parts import Build

# Power for everything except the CPU and GPU: motherboard, RAM, SSD and fans.
REST_OF_SYSTEM_W = 75
# Extra PSU capacity on top of the estimated load. Covers short power spikes,
# Intel CPUs drawing more than their base power, and PSU ageing.
PSU_HEADROOM = 1.3


class Problem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str


def check_socket(build: Build) -> list[Problem]:
    problems: list[Problem] = []
    if build.cpu.socket != build.motherboard.socket:
        problems.append(
            Problem(
                code="socket_mismatch",
                message=(
                    f"{build.cpu.name} uses socket {build.cpu.socket}, "
                    f"but {build.motherboard.name} has socket {build.motherboard.socket}."
                ),
            )
        )
    return problems


def check_memory_type(build: Build) -> list[Problem]:
    problems: list[Problem] = []
    if build.ram.memory_type != build.motherboard.memory_type:
        problems.append(
            Problem(
                code="memory_type_mismatch",
                message=(
                    f"{build.ram.name} uses {build.ram.memory_type}, "
                    f"but {build.motherboard.name} supports {build.motherboard.memory_type}."
                ),
            )
        )
    return problems


def check_ram_slots(build: Build) -> list[Problem]:
    problems: list[Problem] = []
    if build.ram.modules > build.motherboard.ram_slots:
        problems.append(
            Problem(
                code="too_many_ram_modules",
                message=(
                    f"{build.ram.name} has {build.ram.modules} modules, "
                    f"but {build.motherboard.name} has {build.motherboard.ram_slots} RAM slots."
                ),
            )
        )
    return problems


def check_ram_capacity(build: Build) -> list[Problem]:
    problems: list[Problem] = []
    total_gb = build.ram.modules * build.ram.capacity_per_module_gb
    if total_gb > build.motherboard.max_ram_gb:
        problems.append(
            Problem(
                code="ram_over_capacity",
                message=(
                    f"{build.ram.name} has {total_gb} GB in total, "
                    f"but {build.motherboard.name} supports at most "
                    f"{build.motherboard.max_ram_gb} GB."
                ),
            )
        )
    return problems


def check_display(build: Build) -> list[Problem]:
    problems: list[Problem] = []
    if build.gpu is None and not build.cpu.has_igpu:
        problems.append(
            Problem(
                code="no_display_output",
                message=(
                    f"{build.cpu.name} has no integrated graphics and the build has no "
                    f"graphics card, so nothing can be shown on a monitor."
                ),
            )
        )
    return problems


def required_psu_w(build: Build) -> int:
    """The smallest PSU wattage this build should have.

    The estimated load (CPU + GPU + rest of the system) plus headroom, and never
    less than the GPU maker's recommended PSU.
    """
    gpu_w = build.gpu.power_w if build.gpu else 0
    load_w = build.cpu.tdp_w + gpu_w + REST_OF_SYSTEM_W
    required = math.ceil(load_w * PSU_HEADROOM)
    if build.gpu:
        required = max(required, build.gpu.recommended_psu_w)
    return required


def check_psu_wattage(build: Build) -> list[Problem]:
    problems: list[Problem] = []
    required = required_psu_w(build)
    if build.psu.wattage_w < required:
        problems.append(
            Problem(
                code="psu_too_weak",
                message=(
                    f"{build.psu.name} gives {build.psu.wattage_w} W, "
                    f"but this build needs at least {required} W."
                ),
            )
        )
    return problems


def check_psu_connectors(build: Build) -> list[Problem]:
    problems: list[Problem] = []
    gpu, psu = build.gpu, build.psu
    if gpu is None:
        return problems
    if gpu.needs_12vhpwr and not psu.has_12vhpwr:
        problems.append(
            Problem(
                code="missing_12vhpwr",
                message=(
                    f"{gpu.name} needs a 12VHPWR (16-pin) power cable, "
                    f"but {psu.name} doesn't have one."
                ),
            )
        )
    if gpu.pcie_8pin_connectors > psu.pcie_8pin_connectors:
        problems.append(
            Problem(
                code="not_enough_pcie_connectors",
                message=(
                    f"{gpu.name} needs {gpu.pcie_8pin_connectors} PCIe 8-pin cables, "
                    f"but {psu.name} has {psu.pcie_8pin_connectors}."
                ),
            )
        )
    return problems


def check_ssd_slot(build: Build) -> list[Problem]:
    problems: list[Problem] = []
    ssd, board = build.ssd, build.motherboard
    if ssd.form_factor == "M.2" and board.m2_slots == 0:
        problems.append(
            Problem(
                code="no_m2_slot",
                message=f"{ssd.name} is an M.2 drive, but {board.name} has no M.2 slot.",
            )
        )
    if ssd.form_factor == "2.5in" and board.sata_ports == 0:
        problems.append(
            Problem(
                code="no_sata_port",
                message=f"{ssd.name} needs a SATA port, but {board.name} has none.",
            )
        )
    return problems


# Every rule, in the order their problems are reported. A new rule is added here.
RULES: tuple[Callable[[Build], list[Problem]], ...] = (
    check_socket,
    check_memory_type,
    check_ram_slots,
    check_ram_capacity,
    check_display,
    check_psu_wattage,
    check_psu_connectors,
    check_ssd_slot,
)


def check_build(build: Build) -> list[Problem]:
    """Run every rule. The build is compatible when the list is empty."""
    problems: list[Problem] = []
    for rule in RULES:
        problems.extend(rule(build))
    return problems
