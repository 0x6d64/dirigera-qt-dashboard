"""\"Remember this hub\": saving the verified credentials (t-103, req-28)."""

import configparser
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from conftest import StubHub

import dashboard
import workers
from settings import save_hub_credentials


def _hub_section(path: Path) -> dict[str, str]:
    config = configparser.ConfigParser(interpolation=None)
    config.read(path, encoding="utf-8")
    return dict(config["hub"])


def test_creates_the_file(tmp_path: Path) -> None:
    path = tmp_path / "config.ini"
    save_hub_credentials(path, "10.0.0.2", "ab%cd")
    assert _hub_section(path) == {"ip_address": "10.0.0.2", "token": "ab%cd"}
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_keeps_comments_other_sections_and_newlines(
    tmp_path: Path, newline: str
) -> None:
    path = tmp_path / "config.ini"
    before = [
        "# mine",
        "[hub]",
        "# the address",
        "ip_address = 10.0.0.1",
        "TOKEN: old",
        "",
        "[energy]",
        "price_per_kwh = 2",
    ]
    path.write_bytes(newline.join(before).encode())
    save_hub_credentials(path, "10.0.0.2", "new")
    after = before[:3] + ["ip_address = 10.0.0.2", "token = new"] + before[5:]
    assert path.read_bytes().decode() == newline.join(after) + newline


def test_adds_a_missing_section_and_key(tmp_path: Path) -> None:
    path = tmp_path / "config.ini"
    path.write_text("[energy]\nprice_per_kwh = 2\n", encoding="utf-8")
    save_hub_credentials(path, "10.0.0.2", "tok")
    assert _hub_section(path)["token"] == "tok"
    path.write_text("[hub]\nip_address = 10.0.0.1\n", encoding="utf-8")
    save_hub_credentials(path, "10.0.0.2", "tok")
    assert _hub_section(path) == {"ip_address": "10.0.0.2", "token": "tok"}


@pytest.mark.parametrize(
    "content", ["no section header\n", "[hub]\ntoken = a\n  continued\n"]
)
def test_leaves_a_file_it_cannot_edit(tmp_path: Path, content: str) -> None:
    path = tmp_path / "config.ini"
    path.write_text(content, encoding="utf-8")
    with pytest.raises((configparser.Error, ValueError)):
        save_hub_credentials(path, "10.0.0.2", "tok")
    assert path.read_text(encoding="utf-8") == content


def _connect(window: Any, wait_until: Callable[..., None]) -> None:
    window.connection_block.ip_input.setText("10.0.0.2")
    window.connection_block.token_input.setText("secret")
    window.connect_to_hub()
    wait_until(
        lambda: window._connect_worker is None and window._refresh_worker is None
    )


@pytest.mark.parametrize("remember", [True, False])
def test_saved_after_connect_only_when_ticked(
    window: Any,
    monkeypatch: pytest.MonkeyPatch,
    wait_until: Callable[..., None],
    remember: bool,
) -> None:
    monkeypatch.setattr(workers, "Hub", lambda token, ip_address: StubHub())
    assert window.connection_block.remember_box.isChecked()
    window.connection_block.remember_box.setChecked(remember)
    _connect(window, wait_until)
    assert window.hub is not None
    assert dashboard.CONFIG_PATH.exists() is remember
    if remember:
        assert _hub_section(dashboard.CONFIG_PATH)["token"] == "secret"


def test_a_failed_connect_saves_nothing(
    window: Any, wait_until: Callable[..., None]
) -> None:
    _connect(window, wait_until)  # the default stub refuses
    assert window.hub is None
    assert not dashboard.CONFIG_PATH.exists()


def test_a_save_problem_is_reported_without_the_token(
    window: Any,
    monkeypatch: pytest.MonkeyPatch,
    wait_until: Callable[..., None],
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(workers, "Hub", lambda token, ip_address: StubHub())
    dashboard.CONFIG_PATH.write_text("token = secret\n", encoding="utf-8")
    _connect(window, wait_until)
    assert window.hub is not None
    assert "could not save to config.ini" in window.status_label.text()
    assert "secret" not in window.status_label.text() + caplog.text


@pytest.mark.parametrize(
    "content",
    [
        "[hub]\n  ip_address = 10.0.0.2\n  token = tok\n",
        "[hub] # mine\nip_address=10.0.0.2\ntoken: tok\n",
    ],
)
def test_unchanged_values_leave_the_file_alone(tmp_path: Path, content: str) -> None:
    path = tmp_path / "config.ini"
    path.write_bytes(content.encode())
    save_hub_credentials(path, "10.0.0.2", "tok")
    assert path.read_bytes() == content.encode()
    save_hub_credentials(path, "10.0.0.3", "new")
    assert _hub_section(path) == {"ip_address": "10.0.0.3", "token": "new"}


def test_an_unreadable_file_is_reported_without_its_lines(window: Any) -> None:
    dashboard.CONFIG_PATH.write_text("token = secret\n", encoding="utf-8")
    window.load_config()
    text = window.status_label.text()
    assert "line 1" in text
    assert "secret" not in text
