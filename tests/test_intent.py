import pytest
from pydantic import ValidationError

from backend.llm.intent import (
    KZT_PER_USD,
    LAPTOP_WARNING,
    Game,
    UserIntent,
    max_price_kzt,
    missing_info,
    pick_profile,
    to_engine_request,
)

CYBERPUNK = Game(name="Cyberpunk 2077", demand="gpu_heavy")
DOTA = Game(name="Dota 2", demand="cpu_heavy")
CS2 = Game(name="Counter-Strike 2", demand="cpu_heavy")


# --- budget ---


def test_budget_may_go_5_percent_over():
    assert max_price_kzt(500_000, strict=False) == 525_000


def test_strict_budget_is_never_exceeded():
    assert max_price_kzt(500_000, strict=True) == 500_000


def test_dollars_are_converted_to_tenge():
    intent = UserIntent(budget_amount=1000, budget_currency="USD", games=[CYBERPUNK])
    request = to_engine_request(intent)
    assert request.budget_kzt == 1000 * KZT_PER_USD
    assert request.max_price_kzt == 1000 * KZT_PER_USD * 105 // 100


def test_currency_defaults_to_tenge():
    assert UserIntent(budget_amount=500_000).budget_currency == "KZT"


# --- what's missing ---


def test_nothing_missing():
    assert missing_info(UserIntent(budget_amount=500_000, games=[DOTA])) == []


def test_no_budget_means_ask():
    assert missing_info(UserIntent(games=[DOTA])) == ["budget"]


def test_empty_message_means_ask_everything():
    assert missing_info(UserIntent()) == ["budget", "use"]


def test_engine_request_refuses_missing_budget():
    with pytest.raises(ValueError):
        to_engine_request(UserIntent(games=[DOTA]))


# --- profile ---


def test_most_demanding_game_decides():
    profile, _ = pick_profile(UserIntent(games=[CYBERPUNK, DOTA]))
    assert profile == "gaming_gpu_heavy"


def test_only_cpu_heavy_games():
    profile, _ = pick_profile(UserIntent(games=[DOTA, CS2]))
    assert profile == "gaming_cpu_heavy"


def test_known_game_table_overrides_llm_guess():
    wrong_guess = Game(name="DOTA 2", demand="gpu_heavy")  # also checks case
    profile, _ = pick_profile(UserIntent(games=[wrong_guess]))
    assert profile == "gaming_cpu_heavy"


def test_unknown_game_uses_llm_guess():
    indie = Game(name="Some Indie Shooter", demand="cpu_heavy")
    profile, _ = pick_profile(UserIntent(games=[indie]))
    assert profile == "gaming_cpu_heavy"


def test_gaming_without_games_is_gpu_heavy():
    profile, _ = pick_profile(UserIntent(uses=["gaming"]))
    assert profile == "gaming_gpu_heavy"


def test_gaming_plus_coding_is_gaming():
    profile, warnings = pick_profile(UserIntent(uses=["coding"], games=[DOTA]))
    assert profile == "gaming_cpu_heavy"
    assert warnings == []


def test_coding_only_is_office_without_warnings():
    assert pick_profile(UserIntent(uses=["coding"])) == ("office", [])


# --- uses outside v1: closest profile plus a warning ---


def test_video_editing_uses_office_with_warning():
    profile, warnings = pick_profile(UserIntent(uses=["video_editing"]))
    assert profile == "office"
    assert len(warnings) == 1


def test_machine_learning_uses_gpu_heavy_with_warning():
    profile, warnings = pick_profile(UserIntent(uses=["machine_learning"]))
    assert profile == "gaming_gpu_heavy"
    assert len(warnings) == 1


def test_streaming_adds_multitasking_and_warning():
    intent = UserIntent(budget_amount=500_000, uses=["gaming", "streaming"], games=[CS2])
    request = to_engine_request(intent)
    assert request.profile == "gaming_cpu_heavy"
    assert request.heavy_multitasking is True
    assert len(request.warnings) == 1


def test_laptop_request_gets_a_desktop_with_warning():
    _, warnings = pick_profile(UserIntent(uses=["office"], wants_laptop=True))
    assert warnings == [LAPTOP_WARNING]


# --- validation: the LLM can't sneak in nonsense ---


def test_unknown_field_is_rejected():
    with pytest.raises(ValidationError):
        UserIntent(budget_amount=500_000, mood="happy")


def test_zero_budget_is_rejected():
    with pytest.raises(ValidationError):
        UserIntent(budget_amount=0)


def test_unknown_use_is_rejected():
    with pytest.raises(ValidationError):
        UserIntent(uses=["crypto_mining"])
