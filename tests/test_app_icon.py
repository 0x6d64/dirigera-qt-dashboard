from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from main import APP_ID, set_app_icon


def test_app_icon_is_set(qapp: QApplication) -> None:
    before = qapp.windowIcon()
    qapp.setWindowIcon(QIcon())
    try:
        set_app_icon(qapp)
        assert not qapp.windowIcon().pixmap(32, 32).isNull()
    finally:
        qapp.setWindowIcon(before)


def test_shortcut_script_uses_the_same_taskbar_id() -> None:
    script = Path(__file__).parents[1] / "tools" / "create_shortcut.ps1"
    assert f'$appId = "{APP_ID}"' in script.read_text(encoding="utf-8")
