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

## 2026-12-05: Compatibility rules return a list of problems

**Decision:** Each rule is a function `Build -> list[Problem]`. `check_build` runs every rule in `RULES` and joins their lists; a build is compatible when the result is empty. Each `Problem` has a short `code` and a message that names the parts and the numbers.
**Why:** The user sees every problem at once, the LLM can explain a problem from its message, tests can assert which rule failed, and a new rule is one function plus one line in `RULES`.
**Alternatives:** Return `True`/`False`. Rejected because it can't say what is wrong or report several problems.

## 2026-12-05: PSU wattage = estimated load × 1.3, at least the GPU maker's recommendation

**Decision:** Required wattage is `(CPU tdp_w + GPU power_w + 75 W) × 1.3`, rounded up, and never below the GPU's `recommended_psu_w`. The 75 W covers the motherboard, RAM, SSD and fans.
**Why:** 30% headroom covers short GPU power spikes, Intel CPUs drawing more than their base power under load (`tdp_w` is Intel's base power: the i7-14700K can draw 253 W), and PSU ageing. GPU makers' recommendations already include a typical CPU, so they set a floor.
**Alternatives:** Only the GPU recommendation (ignores CPU differences and office builds without a GPU). Store each CPU's maximum turbo power (more accurate; revisit if Intel builds come out underpowered).

## 2026-12-05: A 12VHPWR GPU needs a PSU with a native 12VHPWR cable

**Decision:** A GPU with `needs_12vhpwr` is only compatible with a PSU that has `has_12vhpwr`, even though most such GPUs ship with an adapter from 8-pin cables.
**Why:** The users are beginners, and badly seated adapters are a known cause of melted 16-pin connectors. Rejecting a few workable combinations is better than recommending a risky one.
**Alternatives:** Accept a PSU with enough 8-pin connectors for the adapter. Needs the adapter's cable count per GPU, which the data doesn't have.

## 2026-12-05: Known gaps in the v1 compatibility rules

**Decision:** v1 does not check: whether a board's M.2 slots accept SATA M.2 drives (some are NVMe-only), case size or GPU length (cases aren't in v1), CPU cooler height or included cooler, or BIOS updates needed for newer CPUs on older boards.
**Why:** The data for these isn't in the part models yet. Each can become one more rule later.

## 2026-12-05: Performance comes from benchmark numbers per chip

**Decision:** Each CPU and GPU has a `chip` field (e.g. `"RTX 5070 Ti"`). `backend/engine/benchmarks.json` maps each chip to relative performance numbers from public reviews: one number per GPU chip (RTX 5060 Ti 16GB = 100), and two per CPU chip, `gaming` (Ryzen 7 7800X3D = 100) and `multicore` (Core i7-14700K = 100).
**Why:** Specs don't predict performance: the RTX 5060 Ti and RX 7800 XT both have 16 GB but very different speed, and the 8-core 7800X3D beats the 10-core i5-14400 in games. Products built on the same chip perform within a few percent, so the market needs a few dozen numbers, not one per shop listing. CPUs get two numbers because gaming and multi-core rankings differ.
**Alternatives:** Derive performance from specs (cores, clocks, VRAM). Rejected as wrong too often. Store a number on every product. Rejected because the same number would be copied across many listings and drift apart.

## 2026-12-05: Build score is a weighted geometric mean of CPU and GPU performance

**Decision:** `score = GPU^w × CPU^(1−w) × ram_factor × ssd_factor`, with three profiles:

| Profile | GPU weight `w` | CPU number used |
|---|---|---|
| `gaming_gpu_heavy` (graphics-heavy games, high settings) | 0.7 | `gaming` |
| `gaming_cpu_heavy` (strategy, esports at high FPS, Dota 2) | 0.45 | `gaming` |
| `office` (office work, coding) | 0, GPU ignored | `multicore` |

`ram_factor` and `ssd_factor` are 1.0 at "enough" and lower below it, with no bonus above it. RAM "enough": 16 GB office, 32 GB gaming, one step more with heavy multitasking. SSD "enough": 500 GB office, 1 TB gaming. Price is not part of the score; the optimizer maximizes score within the budget, and the cheaper build wins a tie.
**Why:** A geometric mean punishes unbalanced builds (a fast GPU with a weak CPU) that an ordinary average would rate highly. Weights express what matters for each use. The profile split follows what limits frame rate (GPU or CPU), not game genre: competitive shooters at very high FPS are CPU-limited. A geometric mean also ignores the scale of each benchmark, because rescaling one number multiplies every build's score by the same constant.
**Alternatives:** Weighted arithmetic sum (rewards unbalanced builds). One gaming profile (ignores CPU-heavy games). The weights and factors are first guesses, to be checked with evals in week 4.

## 2026-12-05: GPU compute for work is v2

**Decision:** The `office` profile ignores the GPU in v1. Using the GPU for work (machine learning, 3D rendering) is planned for v2.
**Why:** It needs extra data, such as CUDA support and VRAM requirements, that the part models don't have.

## 2026-12-13: Brute-force optimizer first

**Decision:** `optimize()` tries every combination of parts, skips builds over budget (checked first, because it is cheapest) or with compatibility problems, and returns the highest-scoring one. On equal scores the cheaper build wins. A build that scores 0 is never returned, so a gaming request with a budget too small for a graphics card gets `None`, not a PC without one.
**Why:** With the fixture's ~45,000 combinations brute force takes well under a second and is obviously correct, so it is the reference that a faster search can be tested against.
**Alternatives:** Start with a smarter search (pruning parts that are both pricier and slower). Planned next, once real shop data makes brute force too slow.

## 2026-12-17: Faster optimizer by filtering and pruning dominated parts

**Decision:** `optimize_fast()` gives the same result as `optimize()` with less work, in two ways. First, nested loops skip CPU/board pairs with different sockets and board/RAM pairs with different memory types before the inner loop runs. Second, before the loops, PSUs, SSDs and GPUs are pruned: a part is dropped if another part of the same type is no more expensive, at least as good for the score, and no harder to fit into a build. For GPUs "no harder to fit" means no more power, no higher recommended PSU, no more PCIe connectors, and needing 12VHPWR only if the other one does. If two parts dominate each other (identical), the one earlier in the list is kept. CPUs, RAM and motherboards are not pruned yet.
**Why:** The number of combinations is the product of the list sizes, so real shop data with hundreds of parts per type would make brute force far too slow. A differential test runs both functions on budgets from 200k to 1.2M for every profile and requires the same score and price, so any pruning rule that drops a part the best build needed fails the tests. The tie rule exists because two equal parts would otherwise remove each other.
**Alternatives:** Prune by price and performance alone. Rejected: a faster, cheaper GPU that needs a bigger PSU can't replace a slower one in a tight build. Prune CPUs, RAM and boards too. Deferred until real data shows it is needed. The dominance rules only compare fields the score or compatibility rules use (VRAM and SSD PCIe generation are ignored), so they must be updated whenever scoring changes.

## 2026-12-17: The intent parser extracts, Python decides

**Decision:** The LLM fills in `UserIntent` (`backend/llm/intent.py`) with only what the user said: budget amount and currency (tenge unless stated; the upper end of a range), whether the budget is strict, the games mentioned (official name plus the LLM's guess whether the GPU or CPU limits them), the uses, heavy multitasking, and whether a laptop was asked for. Missing information stays empty and is never guessed. Python then turns it into an `EngineRequest`:
- **Currency:** dollars are converted at a rate set in code (`KZT_PER_USD`). The reply shows prices in the user's currency.
- **Budget tolerance:** a build may cost up to 5% over the stated budget, unless the user says it is a hard limit.
- **Missing budget or use:** the engine doesn't run; the app asks follow-up questions (games, expectations, plans, and the budget).
- **Profile:** the most demanding game decides (Cyberpunk + Dota is GPU-heavy, because a PC that runs Cyberpunk runs Dota). Only CPU-heavy games give `gaming_cpu_heavy`. Gaming without a named game, and machine learning, give `gaming_gpu_heavy`. Everything else is `office`. A table of known games overrides the LLM's guess.
- **Uses outside v1** (video editing, 3D rendering, streaming, machine learning, laptops): the closest profile, plus a warning that says what isn't considered. Streaming also sets heavy multitasking.
**Why:** LLM output varies and is hard to test, so the LLM only reads. Currency math, the tolerance and the profile rules are plain functions with unit tests. The 5% tolerance lives in code, not in the prompt, so the same request always gets the same limit. `Literal` types and `extra="forbid"` make Pydantic reject anything the LLM invents.
**Alternatives:** Let the LLM output the final budget in tenge and the profile directly. Rejected: untestable, and the LLM doesn't know the exchange rate. Refuse uses outside v1. Rejected: a close build with an honest warning is more useful. FPS targets per game and owned parts are left for later (v2 and week 4).

## 2026-12-29: `/build` returns a status, and the page is plain HTML

**Decision:** `POST /build` always returns the same shape with a `status`: `ok`, `needs_info` or `no_build`. All three are HTTP 200, and error codes are kept for broken requests. The page is plain HTML, CSS and JavaScript, served by FastAPI. Its current style is a first version and will change.
**Why:** The page has to know why there is no build: ask a question, or suggest a bigger budget. One page with one form doesn't need a framework or a build step.
**Alternatives:** Return `Build | None`. Rejected: `null` doesn't say what went wrong. React: possible later without changing the API.
