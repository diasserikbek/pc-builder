import anthropic
import pytest
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.llm.intent import LAPTOP_WARNING, Game, UserIntent

client = TestClient(app)
CYBERPUNK = Game(name="Cyberpunk 2077", demand="gpu_heavy")


def use_intent(monkeypatch, intent):
    """Make the API behave as if the parser returned this intent."""
    monkeypatch.setattr("backend.api.main.parse_intent", lambda text: intent)


def test_missing_budget_asks_for_it(monkeypatch):
    use_intent(monkeypatch, UserIntent(games=[CYBERPUNK]))

    response = client.post("/build", json={"text": "ПК для игр"})

    assert response.status_code == 200
    assert response.json()["status"] == "needs_info"
    assert response.json()["missing"] == ["budget"]


def test_too_small_budget_finds_no_build(monkeypatch):
    use_intent(monkeypatch, UserIntent(games=[CYBERPUNK], budget_amount=50_000))

    response = client.post("/build", json={"text": "ПК за 50к"})

    assert response.json()["status"] == "no_build"
    assert response.json()["build"] is None


def test_finds_build(monkeypatch):
    use_intent(monkeypatch, UserIntent(games=[CYBERPUNK], budget_amount=500_000))

    response = client.post("/build", json={"text": "ПК за 500к"})

    assert response.json()["status"] == "ok"
    assert response.json()["build"] is not None


def test_laptop_warning(monkeypatch):
    use_intent(monkeypatch, UserIntent(games=[CYBERPUNK], budget_amount=500_000, wants_laptop=True))

    response = client.post("/build", json={"text": "ПК за 500к"})

    assert response.json()["status"] == "ok"
    assert response.json()["build"] is not None
    assert response.json()["warnings"] == [LAPTOP_WARNING]


def test_5percent_allowance(monkeypatch):
    use_intent(monkeypatch, UserIntent(games=[CYBERPUNK], budget_amount=450_000))

    response = client.post("/build", json={"text": "ПК за 450к"})

    assert response.json()["status"] == "ok"
    assert response.json()["build"] is not None
    assert response.json()["build"]["gpu"]["chip"] == "RX 7800 XT"


def test_total_is_the_sum_of_the_parts(monkeypatch):
    use_intent(monkeypatch, UserIntent(games=[CYBERPUNK], budget_amount=500_000))

    data = client.post("/build", json={"text": "ПК за 500к"}).json()

    prices = [part["price_kzt"] for part in data["build"].values() if part is not None]
    assert data["total_price_kzt"] == sum(prices)


def test_the_page_is_served():
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (anthropic.AnthropicError("no credits"), 503),
        (ValueError("refused"), 422),
    ],
)
def test_parser_errors_become_clear_status_codes(monkeypatch, error, status_code):
    def broken_parse_intent(text):
        raise error

    monkeypatch.setattr("backend.api.main.parse_intent", broken_parse_intent)

    response = client.post("/build", json={"text": "ПК за 500к"})

    assert response.status_code == status_code


@pytest.mark.parametrize("text", ["", "   ", "а" * 1001])
def test_empty_and_very_long_messages_are_rejected(text):
    assert client.post("/build", json={"text": text}).status_code == 422
