from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="PC Builder KZ", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


class BuildRequest(BaseModel):
    text: str


@app.post("/build")
def build(request: BuildRequest) -> dict[str, str]:
    return {"you_said": request.text}
