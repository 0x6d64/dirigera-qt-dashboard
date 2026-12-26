import ctypes
import logging
import sys
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

import theme
from dashboard import DirigeraDashboard

ICON_PATH = Path(__file__).resolve().parent / "assets" / "icon.ico"
# Without an ID of its own, Windows groups the window under Python in the
# taskbar and shows Python's icon there.
APP_ID = "dirigera-qt-dashboard"


def set_app_icon(app: QApplication) -> None:
    """Show the app icon on the window and in the taskbar."""
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    app.setWindowIcon(QIcon(str(ICON_PATH)))


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    app = QApplication(sys.argv)
    set_app_icon(app)
    app.setStyleSheet(theme.generate_stylesheet())
    dashboard = DirigeraDashboard()
    dashboard.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
