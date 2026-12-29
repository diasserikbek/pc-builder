# PC Builder KZ

An AI-assisted PC builder for the Kazakhstan market. Describe what you need in plain language, for example *"gaming + coding, 500k tenge"*. The system finds current prices in Kazakh online shops, checks that the parts work together and suggests the best build for your budget.

> **Status: in progress.** The project scaffold is in place; scrapers, the engine and the LLM layer are not built yet.

## How it works

1. **Intent parsing (LLM)**: turns a free-text request into structured constraints: use case, budget and parts you already own.
2. **Scraping**: one scraper per shop collects current listings and prices in tenge.
3. **Engine (deterministic, no AI)**: checks compatibility and optimizes the build within the budget.
4. **Explanation (LLM)**: explains in plain language why each part was picked.

The LLM never picks parts. It only interprets the request and explains the result, so every build can be reproduced and tested.

## Planned features

- [ ] Scrapers for 1–2 Kazakh shops
- [ ] Matching the same part across shops with embeddings (pgvector)
- [ ] Compatibility checks (socket, RAM type, PSU wattage, form factor)
- [ ] Budget optimizer for gaming and coding/office use cases
- [ ] Parts you already own are fixed constraints that cost nothing
- [ ] Re-optimizing after a budget change swaps as few parts as possible
- [ ] LLM intent parser and explanations behind a provider-agnostic interface
- [x] FastAPI endpoints
- [ ] Eval suite of test requests and scoring scripts
- [x] Web frontend (plain HTML, CSS and JavaScript)

v1 covers the CPU, GPU, motherboard, RAM, PSU and SSD.

### Planned for v2

- [ ] Agent with tools: the LLM calls the engine (`search_parts`, `check_compatibility`, `optimize_build`) to handle follow-up requests such as *"swap the GPU for an AMD one and stay under 450k"*
- [ ] RAG over benchmarks and reviews: explanations cite retrieved test results, for example expected FPS in a given game

## Layout

```
backend/
  scrapers/   one module per shop
  engine/     compatibility checker and optimizer
  llm/        intent parser, agent, explanations, model interface
  api/        FastAPI app
evals/        test requests and scoring scripts
frontend/     the page, served by FastAPI at /
docs/         design decisions log
tests/        pytest suite
```

## Local setup

```bash
cp .env.example .env          # then fill in the values
docker compose up -d db       # Postgres 16 + pgvector
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
uvicorn backend.api.main:app --reload   # then open http://127.0.0.1:8000
```
