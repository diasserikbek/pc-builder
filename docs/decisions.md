# Design decisions

Newest last. Each entry: date, decision, why, alternatives considered.

## 2026-12-02: LLM interprets, the engine decides

**Decision:** The LLM parses the user's intent and explains the result. A deterministic engine (plain Python) chooses the parts.
**Why:** Builds are reproducible and testable, compatibility guarantees come from code rather than from the model, and the model can be swapped without changing results.
**Alternatives:** Have the LLM pick parts directly. Rejected because its output is hard to verify and it can invent compatibility.

## 2026-12-02: Parts the user owns are fixed, zero-cost constraints

**Decision:** Parts the user already owns are pinned in the build and cost 0 against the budget.
**Why:** This handles upgrade scenarios ("I have a 3060, build around it") inside the same optimizer.

## 2026-12-02: Re-optimizing after a budget change penalizes swaps

**Decision:** When the budget changes, re-optimize with a penalty for each part that differs from the previous build.
**Why:** A small budget change should cause a small change to the build, not a new build from scratch.

## 2026-12-02: v1 scope

**Decision:** v1 covers the CPU, GPU, motherboard, RAM, PSU and SSD; use cases are gaming and coding/office; 1–2 shops.
**Why:** This is the smallest scope that still exercises the important compatibility rules (socket, memory type, power).
