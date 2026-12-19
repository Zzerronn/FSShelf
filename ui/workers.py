"""Выполнение длительных операций в отдельном потоке."""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal


class Worker(QThread):
    """Запускает функцию в фоне и возвращает результат сигналом."""

    done = Signal(object)
    failed = Signal(str)
    progress = Signal(int, int)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self) -> None:
        try:
            result = self._fn(self.progress.emit)
        except Exception as exc:  # noqa: BLE001 - ошибка должна дойти до UI
            self.failed.emit(f"{type(exc).__name__}: {exc}")
        else:
            self.done.emit(result)
