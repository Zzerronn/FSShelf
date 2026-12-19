"""Точка входа FSShelf."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow
from ui.resources import app_icon
from ui.theme import QSS

APP_USER_MODEL_ID = "FSShelf.App"


def _set_windows_app_id() -> None:
    """Выделяет приложению собственную кнопку на панели задач со своей иконкой."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except (AttributeError, OSError):
        pass


def main() -> int:
    _set_windows_app_id()
    app = QApplication(sys.argv)
    app.setApplicationName("FSShelf")
    app.setApplicationDisplayName("FSShelf")
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)
    app.setWindowIcon(app_icon())

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
