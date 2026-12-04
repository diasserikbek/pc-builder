import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from backend.engine.parts import CPU, AnyPart

FIXTURE = Path(__file__).parent / "fixtures" / "parts.json"

VALID_CPU = {
    "name": "AMD Ryzen 5 7600",
    "price_kzt": 95000,
    "chip": "Ryzen 5 7600",
    "socket": "AM5",
    "tdp_w": 65,
    "cores": 6,
    "has_igpu": True,
}


def test_fixture_loads():
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    parts = TypeAdapter(list[AnyPart]).validate_python(raw)
    assert len(parts) > 0


def test_valid_cpu_is_accepted():
    cpu = CPU(**VALID_CPU)
    assert cpu.kind == "cpu"
    assert cpu.socket == "AM5"


def test_zero_price_is_rejected():
    with pytest.raises(ValidationError):
        CPU(**{**VALID_CPU, "price_kzt": 0})


def test_unknown_field_is_rejected():
    with pytest.raises(ValidationError):
        CPU(**VALID_CPU, soket="AM5")


def test_unknown_socket_is_rejected():
    with pytest.raises(ValidationError):
        CPU(**{**VALID_CPU, "socket": "AM 5"})
