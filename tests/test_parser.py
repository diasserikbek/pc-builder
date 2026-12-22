from types import SimpleNamespace

from backend.llm.intent import UserIntent
from backend.llm.parser import parse_intent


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
