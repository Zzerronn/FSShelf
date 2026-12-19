"""Ресурсы интерфейса: иконка приложения."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QIcon

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
ICON_ICO = ASSETS_DIR / "icon.ico"
ICON_PNG = ASSETS_DIR / "icon.png"

_cached: QIcon | None = None


def app_icon() -> QIcon:
    """Иконка приложения из assets/icon.ico (с запасным вариантом icon.png)."""
    global _cached
    if _cached is None:
        icon = QIcon()
        for path in (ICON_ICO, ICON_PNG):
            if path.exists():
                icon.addFile(str(path))
        _cached = icon
    return _cached
