from fastapi import FastAPI
from pydantic import BaseModel

from backend.engine.catalog import load_parts
from backend.engine.optimizer import optimize_fast
from backend.engine.parts import Build
from backend.llm.intent import Game, UserIntent, to_engine_request

app = FastAPI(title="PC Builder KZ", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def fake_parse_intent(text: str) -> UserIntent:
    return UserIntent(
        games=[Game(name="Cyberpunk 2077", demand="gpu_heavy")], budget_amount=500_000
    )


class BuildRequest(BaseModel):
    text: str


@app.post("/build")
def create_build(request: BuildRequest) -> Build | None:
    intent = fake_parse_intent(request.text)
    engine_request = to_engine_request(intent)
    parts = load_parts()
    return optimize_fast(
        parts,
        engine_request.max_price_kzt,
        engine_request.profile,
        engine_request.heavy_multitasking,
    )
