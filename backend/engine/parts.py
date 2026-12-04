from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

# Shared vocabularies. Each list lives in one place, so a CPU and a motherboard
# can never disagree on how a socket is spelled.
Socket = Literal["AM4", "AM5", "LGA1700", "LGA1851"]
MemoryType = Literal["DDR4", "DDR5"]
BoardFormFactor = Literal["ATX", "Micro-ATX", "Mini-ITX"]
Efficiency = Literal["80+", "80+ Bronze", "80+ Silver", "80+ Gold", "80+ Platinum", "80+ Titanium"]


class Part(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    price_kzt: int = Field(gt=0)


class CPU(Part):
    kind: Literal["cpu"] = "cpu"
    chip: str  # e.g. "Ryzen 5 7600"; the key for its benchmark numbers
    socket: Socket
    tdp_w: int = Field(gt=0, lt=300)
    cores: int = Field(gt=0, le=64)
    has_igpu: bool  # without one, the build needs a GPU to show anything


class Motherboard(Part):
    kind: Literal["motherboard"] = "motherboard"
    socket: Socket
    chipset: str  # e.g. "B650", "B760"; kept as text because there are many
    memory_type: MemoryType
    ram_slots: int = Field(ge=1, le=8)
    max_ram_gb: int = Field(gt=0, le=512)
    m2_slots: int = Field(ge=0, le=6)
    sata_ports: int = Field(ge=0, le=12)
    form_factor: BoardFormFactor


class RAM(Part):
    kind: Literal["ram"] = "ram"
    memory_type: MemoryType
    modules: int = Field(ge=1, le=8)  # sticks in the kit: a 2x16 GB kit has 2
    capacity_per_module_gb: int = Field(gt=0, le=128)
    speed_mhz: int = Field(gt=0, lt=12000)


class GPU(Part):
    kind: Literal["gpu"] = "gpu"
    chip: str  # e.g. "RTX 5070 Ti"; all brands' cards on one chip share its benchmark
    vram_gb: int = Field(gt=0, le=48)
    power_w: int = Field(gt=0, lt=700)  # total board power
    recommended_psu_w: int = Field(gt=0, le=2000)
    pcie_8pin_connectors: int = Field(ge=0, le=4)
    needs_12vhpwr: bool


class PSU(Part):
    kind: Literal["psu"] = "psu"
    wattage_w: int = Field(gt=0, le=2000)
    efficiency: Efficiency | None = None  # None: no 80+ certification
    pcie_8pin_connectors: int = Field(ge=0, le=8)
    has_12vhpwr: bool


class SSD(Part):
    kind: Literal["ssd"] = "ssd"
    interface: Literal["NVMe", "SATA"]
    form_factor: Literal["M.2", "2.5in"]
    capacity_gb: int = Field(gt=0, le=16000)
    pcie_gen: int | None = Field(default=None, ge=3, le=5)  # NVMe only


# Any part. Pydantic reads "kind" to decide which class to build, so a JSON list
# that mixes CPUs, GPUs and so on loads each item into the right class.
AnyPart = Annotated[CPU | Motherboard | RAM | GPU | PSU | SSD, Field(discriminator="kind")]


class Build(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cpu: CPU
    motherboard: Motherboard
    ram: RAM
    gpu: GPU | None = None  # None: the CPU's integrated graphics drive the display
    psu: PSU
    ssd: SSD  # required: an SSD the user owns is still in the build, at cost 0