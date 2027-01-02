from backend.config import Settings


def test_settings_come_from_the_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    env = tmp_path / ".env"
    env.write_text("LLM_MODEL=some-model\nANTHROPIC_API_KEY=secret-key\n", encoding="utf-8")

    settings = Settings(_env_file=env)

    assert settings.llm_model == "some-model"
    assert settings.anthropic_api_key.get_secret_value() == "secret-key"


def test_an_empty_model_keeps_the_default(tmp_path, monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    env = tmp_path / ".env"
    env.write_text("LLM_MODEL=\n", encoding="utf-8")

    assert Settings(_env_file=env).llm_model == "claude-haiku-5-5"


def test_printing_the_settings_hides_the_key():
    assert "secret-key" not in repr(Settings(anthropic_api_key="secret-key"))
