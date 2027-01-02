from pathlib import Path
from typing import Literal

import anthropic
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from backend.engine.catalog import load_parts
from backend.engine.optimizer import build_price, optimize_fast
from backend.engine.parts import Build
from backend.llm.intent import missing_info, to_engine_request
from backend.llm.parser import parse_intent

FRONTEND_DIR = Path(__file__).parents[2] / "frontend"

app = FastAPI(title="PC Builder KZ", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


class BuildRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)  # only spaces counts as empty

    text: str = Field(min_length=1, max_length=1000)  # every character costs money


class BuildResponse(BaseModel):
    status: Literal["ok", "needs_info", "no_build"]
    build: Build | None = None
    total_price_kzt: int | None = None
    missing: list[str] = []
    warnings: list[str] = []


@app.post("/build")
def create_build(request: BuildRequest) -> BuildResponse:
    try:
        intent = parse_intent(request.text)
    except anthropic.AnthropicError as error:  # no internet, no credits, a wrong key, ...
        raise HTTPException(503, "The language model is unavailable.") from error
    except ValueError as error:  # Claude refused, or its answer didn't fit UserIntent
        raise HTTPException(422, "The message couldn't be understood.") from error

    missing = missing_info(intent)
    if missing:
        return BuildResponse(status="needs_info", missing=missing)

    engine_request = to_engine_request(intent)
    best = optimize_fast(
        load_parts(),
        engine_request.max_price_kzt,
        engine_request.profile,
        engine_request.heavy_multitasking,
    )

    if best is None:
        return BuildResponse(status="no_build", warnings=engine_request.warnings)

    return BuildResponse(
        status="ok",
        build=best,
        total_price_kzt=build_price(best),
        warnings=engine_request.warnings,
    )


# Serves the page at "/". It must stay last: it matches every URL the endpoints above don't.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
