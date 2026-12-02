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

## 2026-12-02: A part's price is always the real shop price

**Decision:** `price_kzt` is an integer number of tenge and must be greater than 0. The "owned parts cost 0" rule is applied by the optimizer when it totals a build, not stored on the part.
**Why:** A price of 0 in the data always means a scraping or data-entry error, so validation can catch it. Keeping the real price of owned parts also lets explanations say how much the user saved.
**Alternatives:** Allow `price_kzt = 0` for owned parts. Rejected because it mixes facts about the part with facts about one user's build.

## 2026-12-02: Part models reject unknown fields

**Decision:** All part models use `extra="forbid"`.
**Why:** By default Pydantic silently drops unknown fields, so a typo like `"soket"` in a fixture or scraper output would lose data without an error.

## 2026-12-02: A build always has an SSD; the GPU is optional

**Decision:** `Build.ssd` is required. `Build.gpu` is optional, because a CPU with integrated graphics can drive the display.
**Why:** A PC without storage can't run an operating system. A user who already owns an SSD is handled by the owned-parts rule: their SSD is in the build at cost 0.
**Alternatives:** Make `ssd` optional for users who bring their own drive. Rejected because it duplicates what owned parts already do.
