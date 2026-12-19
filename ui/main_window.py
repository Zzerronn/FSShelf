"""Главное окно FSShelf."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.config import APP_TITLE, load_settings, save_settings
from ui.clean_tab import CleanTab
from ui.resources import app_icon
from ui.settings_tab import SettingsTab
from ui.sort_tab import SortTab


class MainWindow(QMainWindow):
    source_changed = Signal(str)
    settings_changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.settings = load_settings()

        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(app_icon())
        size = self.settings.get("window", {})
        self.resize(int(size.get("w", 1180)), int(size.get("h", 780)))
        self.setMinimumSize(920, 640)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 14, 16, 10)
        layout.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("FSShelf")
        title.setObjectName("Title")
        header.addWidget(title)
        header.addStretch(1)
        layout.addLayout(header)

        folder_row = QHBoxLayout()
        folder_row.addWidget(QLabel("Папка:"))
        self.folder_edit = QLineEdit(self.settings["source_dir"])
        self.folder_edit.setPlaceholderText("Путь к папке с файлами")
        self.folder_edit.editingFinished.connect(self._on_folder_edited)
        browse = QPushButton("Обзор…")
        browse.clicked.connect(self._browse)
        self.refresh_btn = QPushButton("Обновить")
        self.refresh_btn.setToolTip("Перечитать список файлов из выбранной папки (F5)")
        self.refresh_btn.setShortcut(QKeySequence("F5"))
        self.refresh_btn.clicked.connect(self.refresh_all)
        folder_row.addWidget(self.folder_edit, 1)
        folder_row.addWidget(browse)
        folder_row.addWidget(self.refresh_btn)
        layout.addLayout(folder_row)

        self.tabs = QTabWidget()
        self.sort_tab = SortTab(self)
        self.clean_tab = CleanTab(self)
        self.settings_tab = SettingsTab(self)
        self.tabs.addTab(self.sort_tab, "Сортировка")
        self.tabs.addTab(self.clean_tab, "Очистка")
        self.tabs.addTab(self.settings_tab, "Настройки")
        layout.addWidget(self.tabs, 1)

        self.setCentralWidget(central)
        self.statusBar().showMessage("Готово")

    # --- папка-источник -------------------------------------------------
    def source_dir(self) -> Path:
        text = self.folder_edit.text().strip()
        return Path(text) if text else Path(self.settings["source_dir"])

    def set_source_dir(self, path: str) -> None:
        self.folder_edit.setText(str(path))
        self.settings["source_dir"] = str(path)
        save_settings(self.settings)
        self.source_changed.emit(str(path))

    def _on_folder_edited(self) -> None:
        text = self.folder_edit.text().strip()
        if not text or text == self.settings.get("source_dir"):
            return
        self.set_source_dir(text)

    def refresh_all(self) -> None:
        """Перечитывает список файлов из выбранной папки."""
        self.sort_tab.reload()
        self.clean_tab.refresh()
        self.statusBar().showMessage(f"Обновляю список файлов: {self.source_dir()}")

    def _browse(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "Выберите папку", str(self.source_dir())
        )
        if chosen:
            self.set_source_dir(chosen)

    # --- настройки ------------------------------------------------------
    def apply_settings(self, settings: dict) -> None:
        self.settings = settings
        self.folder_edit.setText(str(settings.get("source_dir", "")))
        save_settings(self.settings)
        self.settings_changed.emit()
        self.source_changed.emit(str(settings.get("source_dir", "")))

    def closeEvent(self, event) -> None:  # noqa: N802 - API Qt
        self.settings["window"] = {"w": self.width(), "h": self.height()}
        save_settings(self.settings)
        super().closeEvent(event)
