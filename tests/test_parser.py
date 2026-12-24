from types import SimpleNamespace

import pytest

from backend.llm.intent import UserIntent
from backend.llm.parser import SYSTEM_PROMPT, parse_intent


class FakeMessages:
    def __init__(self, result):
        self.result = result
        self.last_kwargs = None

    def parse(self, **kwargs):
        self.last_kwargs = kwargs
        return self.result


class FakeClient:
    def __init__(self, result):
        self.messages = FakeMessages(result)


def test_returns_the_parsed_intent():
    intent = UserIntent(budget_amount=500_000)
    fake = FakeClient(SimpleNamespace(stop_reason="end_turn", parsed_output=intent))

    assert parse_intent("ПК за 500к", client=fake) is intent


def test_refusal_raises_an_error():
    fake = FakeClient(SimpleNamespace(stop_reason="refusal", parsed_output=None))

    with pytest.raises(ValueError):
        parse_intent("ПК за 500к", client=fake)


def test_sends_the_text_and_the_prompt():
    intent = UserIntent(budget_amount=500_000)
    fake = FakeClient(SimpleNamespace(stop_reason="end_turn", parsed_output=intent))

    parse_intent("ПК за 500к", client=fake)

    sent = fake.messages.last_kwargs
    assert sent["messages"][0]["content"] == "ПК за 500к"
    assert sent["system"] == SYSTEM_PROMPT
    assert sent["output_format"] is UserIntent
