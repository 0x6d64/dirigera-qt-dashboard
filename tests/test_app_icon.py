from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from main import set_app_icon


def test_app_icon_is_set(qapp: QApplication) -> None:
    before = qapp.windowIcon()
    qapp.setWindowIcon(QIcon())
    try:
        set_app_icon(qapp)
        assert not qapp.windowIcon().pixmap(32, 32).isNull()
    finally:
        qapp.setWindowIcon(before)
