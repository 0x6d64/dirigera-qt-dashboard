"""The token script must work on an output that is not UTF-8 (t-109)."""

import io
import sys

import pytest

import generate_token


def test_token_is_printed_on_a_cp1252_output(monkeypatch: pytest.MonkeyPatch) -> None:
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))
    monkeypatch.setattr(sys, "argv", ["generate_token.py", "10.0.0.2"])
    monkeypatch.setattr(generate_token, "send_challenge", lambda ip, verifier: "code")
    monkeypatch.setattr(generate_token, "get_token", lambda ip, code, v: "the-token")
    monkeypatch.setattr("builtins.input", lambda prompt="": "")

    generate_token.main()

    sys.stdout.flush()
    assert b"the-token" in raw.getvalue()
