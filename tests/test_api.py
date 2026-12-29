from fastapi.testclient import TestClient

from backend.api.main import app
from backend.llm.intent import LAPTOP_WARNING, Game, UserIntent

client = TestClient(app)
CYBERPUNK = Game(name="Cyberpunk 2077", demand="gpu_heavy")


def use_intent(monkeypatch, intent):
    """Make the API behave as if the parser returned this intent."""
    monkeypatch.setattr("backend.api.main.fake_parse_intent", lambda text: intent)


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
