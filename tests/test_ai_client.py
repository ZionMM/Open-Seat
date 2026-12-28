"""Tests for src/ai_client.py. They use a fake Gemini, so no key is needed."""

import json
from types import SimpleNamespace

import pytest

from src import ai_client
from src.ai_client import SuggestionError, suggest_hangout

GOOD_ANSWER = {"title": "Chill Board Games", "what_to_expect": "Welcome! We play."}


class FakeGemini:
    """Stands in for the real Gemini client and remembers what it was asked."""

    def __init__(self, answer=None, error=None):
        self.answer = answer
        self.error = error
        self.client_settings = None
        self.request = None
        self.models = self  # So client.models.generate_content() works.

    def __call__(self, **settings):  # Runs when the code calls genai.Client(...).
        self.client_settings = settings
        return self

    def __enter__(self):
        return self

    def __exit__(self, *details):
        return False

    def generate_content(self, **request):
        self.request = request
        if self.error:
            raise self.error
        return SimpleNamespace(text=self.answer)


def use_fake(monkeypatch, **options):
    fake = FakeGemini(**options)
    monkeypatch.setattr(ai_client.genai, "Client", fake)
    return fake


def ask(idea="board games", api_key="fake-key"):
    return suggest_hangout(idea, api_key, title_limit=80, what_to_expect_limit=500)


def test_good_answer_is_returned(monkeypatch):
    use_fake(monkeypatch, answer=json.dumps(GOOD_ANSWER))

    assert ask() == GOOD_ANSWER


def test_request_has_the_right_model_timeout_and_idea(monkeypatch):
    fake = use_fake(monkeypatch, answer=json.dumps(GOOD_ANSWER))

    ask("board games")

    assert fake.request["model"] == "gemini-3.5-flash-lite"
    assert fake.request["contents"] == "board games"
    assert fake.request["config"].thinking_config.thinking_level == "LOW"
    options = fake.client_settings["http_options"]
    assert options.timeout == 30_000  # Milliseconds, so 30 seconds.
    assert options.retry_options.attempts == 1


@pytest.mark.parametrize("api_key", [None, ""])
def test_missing_key_never_contacts_gemini(monkeypatch, api_key):
    fake = use_fake(monkeypatch, answer=json.dumps(GOOD_ANSWER))

    with pytest.raises(SuggestionError):
        ask(api_key=api_key)

    assert fake.client_settings is None


@pytest.mark.parametrize("error", [TimeoutError(), ConnectionError(), ValueError()])
def test_failed_call_gives_suggestion_error(monkeypatch, error):
    use_fake(monkeypatch, error=error)

    with pytest.raises(SuggestionError):
        ask()


@pytest.mark.parametrize(
    "answer",
    [
        None,
        "",
        "not json",
        "[]",
        json.dumps({"title": "Only a title"}),
        json.dumps({**GOOD_ANSWER, "title": 5}),
        json.dumps({**GOOD_ANSWER, "title": "  "}),
        json.dumps({**GOOD_ANSWER, "title": "x" * 81}),
        json.dumps({**GOOD_ANSWER, "what_to_expect": "x" * 501}),
    ],
)
def test_unusable_answer_gives_suggestion_error(monkeypatch, answer):
    use_fake(monkeypatch, answer=answer)

    with pytest.raises(SuggestionError):
        ask()


def test_log_leaves_out_the_idea_and_key(monkeypatch, caplog):
    use_fake(monkeypatch, error=ValueError("secret idea with fake-key"))

    with pytest.raises(SuggestionError):
        ask("secret idea")

    assert "ValueError" in caplog.text
    assert "secret idea" not in caplog.text
    assert "fake-key" not in caplog.text
