"""Settings: config.ini (parsing and saving the hub) and the UI preferences.

Only `QtCore` is imported here, so the parsers stay free of widgets.
"""

import configparser
import ipaddress
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Mapping, Optional, Tuple

from PyQt6.QtCore import QSettings

DEFAULT_DISCOVERY_WORKERS = 50
DEFAULT_DISCOVERY_TIMEOUT = 1.0

# Romania, March 2026, residential price including network costs and taxes.
DEFAULT_PRICE_PER_KWH = 1.54
DEFAULT_CURRENCY = "RON"
MAX_CURRENCY_LENGTH = 8


@dataclass
class DiscoverySettings:
    """Scan scope from the optional [discovery] section of config.ini (t-22)."""

    networks: Optional[List[str]] = None  # None: detect the local networks
    max_workers: int = DEFAULT_DISCOVERY_WORKERS
    timeout: float = DEFAULT_DISCOVERY_TIMEOUT


def parse_discovery_settings(
    section: Mapping[str, str],
) -> Tuple[DiscoverySettings, List[str]]:
    """Read a [discovery] section; return the settings and any problems.

    Every bad value is reported and replaced by its default.
    """
    settings = DiscoverySettings()
    problems: List[str] = []

    raw = section.get("networks", "").strip()
    if raw:
        networks: List[str] = []
        for part in raw.split(","):
            part = part.strip()
            if not part:
                continue
            try:
                networks.append(str(ipaddress.IPv4Network(part, strict=False)))
            except ValueError:
                problems.append(f"networks: '{part}' is not an IPv4 network")
                networks = []
                break
        settings.networks = networks or None

    raw = section.get("max_workers", "").strip()
    if raw:
        try:
            workers = int(raw)
            if not 1 <= workers <= 500:
                raise ValueError
            settings.max_workers = workers
        except ValueError:
            problems.append("max_workers: use a whole number from 1 to 500")

    raw = section.get("timeout", "").strip()
    if raw:
        try:
            timeout = float(raw)
            if not 0.1 <= timeout <= 30:
                raise ValueError
            settings.timeout = timeout
        except ValueError:
            problems.append("timeout: use seconds from 0.1 to 30")

    return settings, problems


@dataclass
class EnergySettings:
    """Energy price from the optional [energy] section of config.ini (req-19)."""

    price_per_kwh: float = DEFAULT_PRICE_PER_KWH
    currency: str = DEFAULT_CURRENCY


def parse_energy_settings(
    section: Mapping[str, str],
) -> Tuple[EnergySettings, List[str]]:
    """Read an [energy] section; return the settings and any problems.

    A comma is accepted as the decimal separator. A blank value means the
    default, as in [discovery]; every other bad value is reported and replaced
    by its default.
    """
    settings = EnergySettings()
    problems: List[str] = []

    raw = section.get("price_per_kwh", "").strip()
    if raw:
        try:
            price = float(raw.replace(",", "."))
            if not 0 < price <= 100:
                raise ValueError
            settings.price_per_kwh = price
        except ValueError:
            problems.append("price_per_kwh: use a number above 0 and up to 100")

    raw = section.get("currency", "").strip()
    if raw:
        if len(raw) <= MAX_CURRENCY_LENGTH:
            settings.currency = raw
        else:
            problems.append(f"currency: use 1 to {MAX_CURRENCY_LENGTH} characters")

    return settings, problems


def _read_sections(text: str) -> dict[str, dict[str, str]]:
    """Every section of an ini text, parsed as the dashboard parses it."""
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(text)
    return {name: dict(config[name]) for name in config.sections()}


def _set_hub_keys(text: str, values: Mapping[str, str]) -> str:
    """`text` with the `[hub]` keys set; every other line stays as it is."""

    def header(line: str) -> Optional[str]:
        match = re.match(r"\[(.+)\]", line.strip())  # as `ConfigParser` reads it
        return match[1] if match else None

    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    if lines and not lines[-1].endswith(("\n", "\r")):
        lines[-1] += newline
    headers = [i for i, line in enumerate(lines) if header(line) is not None]
    start = next((i for i in headers if header(lines[i]) == "hub"), None)
    if start is None:
        gap = [newline] if lines else []
        added = [f"{key} = {value}{newline}" for key, value in values.items()]
        return "".join(lines + gap + [f"[hub]{newline}"] + added)
    end = next((i for i in headers if i > start), len(lines))
    missing = dict(values)
    for index in range(start + 1, end):
        match = re.match(r"(\s*)(ip_address|token)\s*[=:]", lines[index], re.IGNORECASE)
        if match and match[2].lower() in missing:
            key = match[2].lower()
            lines[index] = f"{match[1]}{key} = {missing.pop(key)}{newline}"
    lines[start + 1 : start + 1] = [
        f"{key} = {value}{newline}" for key, value in missing.items()
    ]
    return "".join(lines)


def save_hub_credentials(path: Path, ip_address: str, token: str) -> None:
    """Store the hub's IP and token in `path`, keeping the rest of the file (t-103).

    Creates the file or the `[hub]` section if missing, and replaces the file in
    one step. Raises `OSError`, `UnicodeError`, `configparser.Error` or
    `ValueError`, leaving the file as it was, when it cannot be edited safely.
    """
    text = ""
    if path.exists():
        text = path.read_bytes().decode("utf-8-sig")
    values = {"ip_address": ip_address, "token": token}
    expected = _read_sections(text)
    hub = expected.setdefault("hub", {})
    if all(hub.get(key) == value for key, value in values.items()):
        return  # already saved: leave the file alone
    hub.update(values)
    updated = _set_hub_keys(text, values)
    # An unusual layout must not end up as a different configuration.
    if _read_sections(updated) != expected:
        raise ValueError("the file's layout is not supported")

    # The name is covered by .gitignore: a killed process must not leave a
    # file with the token that git would pick up.
    handle, temporary = tempfile.mkstemp(
        dir=path.parent, prefix=f"{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(updated.encode("utf-8"))
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)


def ui_settings() -> QSettings:
    """The one store for UI preferences (an ini file in the user's config dir)."""
    return QSettings(
        QSettings.Format.IniFormat,
        QSettings.Scope.UserScope,
        "dirigera-qt-dashboard",
        "dashboard",
    )
