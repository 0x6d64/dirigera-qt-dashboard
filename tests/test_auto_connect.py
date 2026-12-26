"""Connect on start with the credentials in config.ini (t-102, req-27)."""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from conftest import StubHub

import dashboard
import workers

Start = Callable[[str], Any]


@pytest.fixture
def probes(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    seen: list[tuple[str, str]] = []

    def hub(token: str, ip_address: str) -> StubHub:
        seen.append((ip_address, token))
        return StubHub()

    monkeypatch.setattr(workers, "Hub", hub)
    return seen


@pytest.fixture
def start(
    qapp: Any,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    wait_until: Callable[..., None],
) -> Iterator[Start]:
    """Start a dashboard with the given config.ini text."""
    windows: list[Any] = []

    def _start(config: str) -> Any:
        path = tmp_path / "config.ini"
        path.write_text(config, encoding="utf-8")
        monkeypatch.setattr(dashboard, "CONFIG_PATH", path)
        windows.append(dashboard.DirigeraDashboard())
        return windows[-1]

    yield _start
    for window in windows:
        window._stop_events()
        wait_until(lambda: not window._running_workers())
        window.deleteLater()


def test_connects_with_both_values(
    start: Start,
    probes: list[tuple[str, str]],
    wait_until: Callable[..., None],
) -> None:
    window = start("[hub]\nip_address = 10.0.0.2\ntoken = tok\n")
    wait_until(lambda: window.hub is not None)
    assert probes == [("10.0.0.2", "tok")]


@pytest.mark.parametrize(
    "config",
    [
        "[hub]\nip_address = 10.0.0.2\n",
        "[hub]\ntoken = tok\n",
        "[hub]\nip_address = 10.0.0.2\ntoken = YOUR_TOKEN_HERE\n",
    ],
)
def test_waits_for_a_click_otherwise(
    start: Start,
    probes: list[tuple[str, str]],
    pump: Callable[[int], None],
    config: str,
) -> None:
    window = start(config)
    pump(50)
    assert probes == []
    assert window._connect_worker is None


def test_closing_first_cancels_the_connect(
    start: Start, probes: list[tuple[str, str]], pump: Callable[[int], None]
) -> None:
    window = start("[hub]\nip_address = 10.0.0.2\ntoken = tok\n")
    window.close()
    pump(50)
    assert probes == []


def test_a_config_warning_survives_connecting(
    start: Start,
    probes: list[tuple[str, str]],
    wait_until: Callable[..., None],
) -> None:
    window = start(
        "[hub]\nip_address = 10.0.0.2\ntoken = tok\n" "[energy]\nprice_per_kwh = no\n"
    )
    wait_until(lambda: window.hub is not None and window._refresh_worker is None)
    assert "price_per_kwh" in window.status_label.text()
