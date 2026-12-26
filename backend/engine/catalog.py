"""The parts the app can choose from.

For now they come from a sample file with approximate prices. In week 5 the scraped
shop data in Postgres replaces it.
"""

from functools import cache
from pathlib import Path

from pydantic import TypeAdapter

from backend.engine.parts import AnyPart

PARTS_FILE = Path(__file__).parent / "sample_parts.json"


@cache
def load_parts(path: Path = PARTS_FILE) -> list[AnyPart]:
    """Read the parts file once; later calls return the same list, so don't change it."""
    return TypeAdapter(list[AnyPart]).validate_json(path.read_text(encoding="utf-8"))
