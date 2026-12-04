# CLAUDE.md

## Project

An AI-powered PC builder for the Kazakhstan market, built as a portfolio project. The user states a use case and budget (e.g. "gaming + coding, 500k tenge"). The system scrapes Kazakh shops, checks compatibility and suggests the best build.

## Architecture

- `backend/scrapers/`: one module per shop (v1: 1–2 Kazakh shops)
- `backend/engine/`: compatibility checker and optimizer. Plain Python, no AI.
- `backend/llm/`: intent parser, agent with tools, explanations, provider-agnostic model interface
- `backend/api/`: FastAPI endpoints
- `frontend/`: empty for now
- `evals/`: test requests and scoring scripts
- `docs/decisions.md`: design decisions log. Add an entry when a design decision is made.

## Key decisions

- The LLM parses intent and explains. The deterministic engine picks parts.
- Parts the user already owns are fixed constraints with cost 0.
- Budget changes: re-optimize with a penalty for swapping parts, so a small budget change swaps few parts.
- v1 parts: CPU, GPU, motherboard, RAM, PSU, SSD. v1 use cases: gaming, coding/office.

## Working rules

- **For the optimizer and scoring in `backend/engine/`, and for `evals/`, explain approaches and review my code. Don't write it for me.** Hints, pseudocode-level discussion of trade-offs, pointing out bugs and suggesting tests to add are fine. Writing the implementation is not.
- Compatibility rules (`backend/engine/compatibility.py`) may be written by Claude; I review them. (Decided 2026-12-05, after I wrote the first two rules myself.)
- Boilerplate, config and frontend are fine to generate.

## Commands

- Install: `pip install -e ".[dev]"`
- Tests: `pytest`
- Lint: `ruff check .`
- Database: `docker compose up -d db` (Postgres 16 + pgvector; needs `.env`, copied from `.env.example`)
- API: `uvicorn backend.api.main:app --reload`
