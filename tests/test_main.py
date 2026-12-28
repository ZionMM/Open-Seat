"""Tests for src/main.py."""

import pytest

from src.main import create_app, get_gemini_key, get_secret_key


@pytest.fixture(autouse=True)
def no_secret_key(monkeypatch):
    # Start every test without a key. Setting it first makes pytest restore the
    # original value afterwards, even if a test loads a new one.
    monkeypatch.setenv("SECRET_KEY", "temporary")
    monkeypatch.delenv("SECRET_KEY")


def test_key_is_read_from_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("SECRET_KEY=abc123\n")

    assert get_secret_key(env_file) == "abc123"


@pytest.mark.parametrize("line", ["", "SECRET_KEY=", "SECRET_KEY=your-key-here"])
def test_unusable_key_gives_clear_error(tmp_path, line):
    env_file = tmp_path / ".env"
    env_file.write_text(line)

    with pytest.raises(RuntimeError, match="SECRET_KEY is missing"):
        get_secret_key(env_file)


def test_missing_env_file_gives_clear_error(tmp_path):
    with pytest.raises(RuntimeError, match="cp .env.example .env"):
        get_secret_key(tmp_path / "no-such-file")


def test_app_uses_the_key_it_is_given(tmp_path):
    app = create_app(tmp_path / "test.db", secret_key="test-key")

    assert app.config["SECRET_KEY"] == "test-key"


@pytest.mark.parametrize(
    "value, expected",
    [("abc123", "abc123"), ("", None), ("your-key-here", None)],
)
def test_gemini_key_is_optional(monkeypatch, value, expected):
    monkeypatch.setenv("GEMINI_API_KEY", value)

    assert get_gemini_key() == expected


def test_app_with_fake_key_ignores_the_real_gemini_key(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_API_KEY", "real-key")

    app = create_app(tmp_path / "test.db", secret_key="test-key")

    assert app.config["GEMINI_API_KEY"] is None
