"""Shared test helpers. pytest loads this file automatically."""

import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from backend.engine.parts import AnyPart, Build

FIXTURE = Path(__file__).parent / "fixtures" / "parts.json"


@pytest.fixture(autouse=True)
def no_real_api_calls(monkeypatch):
    """A test that forgets its fake fails here instead of spending credits."""

    def blocked():
        raise AssertionError("This test tried to call the real Claude API.")

    monkeypatch.setattr("backend.llm.parser.make_client", blocked)


@pytest.fixture(scope="session")
def parts():
    """Every fixture part, looked up by its exact name."""
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return {p.name: p for p in TypeAdapter(list[AnyPart]).validate_python(raw)}


@pytest.fixture
def good_build(parts):
    """A compatible AM5 build with no GPU. Tests swap one part to break one rule."""
    return Build(
        cpu=parts["AMD Ryzen 5 7600"],
        motherboard=parts["MSI PRO B650M-A WIFI"],
        ram=parts["Kingston FURY Beast DDR5 2x16GB 6000MHz"],
        psu=parts["DeepCool PK650D 650W"],
        ssd=parts["Kingston NV3 1TB"],
    )
