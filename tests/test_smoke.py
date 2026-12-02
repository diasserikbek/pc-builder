from fastapi.testclient import TestClient

from backend.api.main import app


def test_packages_import():
    import backend.engine  # noqa: F401
    import backend.llm  # noqa: F401
    import backend.scrapers  # noqa: F401
    import evals  # noqa: F401


def test_health():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
