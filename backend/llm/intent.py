"""What the LLM extracts from the user's message, and how Python turns it into
a request the engine can run.

The LLM only fills in `UserIntent`: it reads, it doesn't decide. Every decision
worth testing (currency conversion, the 5% budget tolerance, which profile to
use, warnings) is made by plain Python below.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.engine.scoring import Profile

Currency = Literal["KZT", "USD"]
Demand = Literal["gpu_heavy", "cpu_heavy"]  # what limits a game's frame rate
Use = Literal[
    "gaming",
    "office",
    "coding",
    "video_editing",
    "3d_rendering",
    "streaming",
    "machine_learning",
    "other",
]

KZT_PER_USD = 520  # set by hand; update when the rate moves (v2: fetch it)
BUDGET_TOLERANCE_PERCENT = 5  # how far over the stated budget a build may go

# Games we know, by lower-case official name. Overrides the LLM's guess.
GAME_DEMAND: dict[str, Demand] = {
    "cyberpunk 2077": "gpu_heavy",
    "red dead redemption 2": "gpu_heavy",
    "black myth: wukong": "gpu_heavy",
    "alan wake 2": "gpu_heavy",
    "counter-strike 2": "cpu_heavy",
    "dota 2": "cpu_heavy",
    "valorant": "cpu_heavy",
    "league of legends": "cpu_heavy",
}

# Uses v1 doesn't score directly. The closest profile is used, with this warning.
USE_WARNINGS: dict[str, str] = {
    "video_editing": "Video editing isn't scored directly: GPU acceleration for editing "
    "is not considered.",
    "3d_rendering": "3D rendering isn't scored directly: GPU rendering is not considered.",
    "streaming": "Streaming isn't scored directly: video encoding is not considered, but "
    "the build gets extra RAM for running several programs at once.",
    "machine_learning": "Machine learning isn't scored directly: CUDA support and VRAM "
    "needs are not checked. The build is chosen for a strong GPU.",
    "other": "Part of the request is outside gaming and office/coding, which is all "
    "this version scores.",
}
LAPTOP_WARNING = "Only desktop PCs are built. This is a desktop for the same needs."


class Game(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=1,
        description='Official English name, e.g. "Counter-Strike 2" for "кс" or "CS".',
    )
    demand: Demand = Field(
        description="What limits this game's frame rate on a typical PC: the graphics "
        "card (gpu_heavy) or the processor (cpu_heavy).",
    )


class UserIntent(BaseModel):
    """Only what the user actually said. Missing information stays empty."""

    model_config = ConfigDict(extra="forbid")

    budget_amount: int | None = Field(
        default=None,
        gt=0,
        description="The budget as a plain number, e.g. 500000 for '500k' or "
        "'полмиллиона'. For a range like '400-500k' use the upper end. "
        "Null if the user gave no budget. Never guess one.",
    )
    budget_currency: Currency = Field(
        default="KZT",
        description="Currency of budget_amount. Tenge unless the user says otherwise.",
    )
    budget_is_strict: bool = Field(
        default=False,
        description="True if the user says the budget is a hard limit "
        "('максимум', 'не больше', 'strictly').",
    )
    games: list[Game] = Field(default=[], description="Every game the user mentions.")
    uses: list[Use] = Field(default=[], description="What the PC will be used for.")
    heavy_multitasking: bool = Field(
        default=False,
        description="True if the user runs many heavy programs at once "
        "(virtual machines, Docker, many apps open while gaming).",
    )
    wants_laptop: bool = Field(default=False, description="True if the user asks for a laptop.")


class EngineRequest(BaseModel):
    """Everything the optimizer needs, decided in Python from a UserIntent."""

    model_config = ConfigDict(extra="forbid")

    budget_kzt: int  # what the user said, in tenge
    max_price_kzt: int  # what the optimizer may spend
    profile: Profile
    heavy_multitasking: bool
    warnings: list[str]


def to_kzt(amount: int, currency: Currency) -> int:
    """The amount in tenge."""
    if currency == "USD":
        return amount * KZT_PER_USD
    return amount


def max_price_kzt(budget_kzt: int, strict: bool) -> int:
    """The most a build may cost: the budget, or 5% more unless the budget is strict."""
    if strict:
        return budget_kzt
    return budget_kzt * (100 + BUDGET_TOLERANCE_PERCENT) // 100


def missing_info(intent: UserIntent) -> list[Literal["budget", "use"]]:
    """What to ask the user before the engine can run. Empty when nothing is missing."""
    missing: list[Literal["budget", "use"]] = []
    if intent.budget_amount is None:
        missing.append("budget")
    if not intent.games and not intent.uses:
        missing.append("use")
    return missing


def game_demand(game: Game) -> Demand:
    """Our table if we know the game, otherwise the LLM's guess."""
    return GAME_DEMAND.get(game.name.casefold(), game.demand)


def pick_profile(intent: UserIntent) -> tuple[Profile, list[str]]:
    """The scoring profile for this request, and warnings for uses v1 doesn't score.

    The most demanding game decides: a PC that runs Cyberpunk well also runs
    Dota, but not the other way around. Gaming without a named game counts as
    GPU-heavy, the safer guess for modern games.
    """
    uses = set(intent.uses)

    if intent.games or "gaming" in uses:
        demands = [game_demand(game) for game in intent.games]
        if demands and all(demand == "cpu_heavy" for demand in demands):
            profile: Profile = "gaming_cpu_heavy"
        else:
            profile = "gaming_gpu_heavy"
    elif "machine_learning" in uses:
        profile = "gaming_gpu_heavy"  # closest: the profile that values the GPU most
    else:
        profile = "office"  # office, coding, and the closest fit for editing and rendering

    warnings = [USE_WARNINGS[use] for use in intent.uses if use in USE_WARNINGS]
    if intent.wants_laptop:
        warnings.append(LAPTOP_WARNING)
    return profile, warnings


def to_engine_request(intent: UserIntent) -> EngineRequest:
    """Turn what the user said into what the optimizer needs.

    Raises ValueError if something is missing; call missing_info() first and ask.
    """
    missing = missing_info(intent)
    if missing:
        raise ValueError(f"Ask the user first, missing: {missing}")

    budget_kzt = to_kzt(intent.budget_amount, intent.budget_currency)
    profile, warnings = pick_profile(intent)
    return EngineRequest(
        budget_kzt=budget_kzt,
        max_price_kzt=max_price_kzt(budget_kzt, intent.budget_is_strict),
        profile=profile,
        heavy_multitasking=intent.heavy_multitasking or "streaming" in intent.uses,
        warnings=warnings,
    )
