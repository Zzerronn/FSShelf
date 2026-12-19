"""Вкладка настроек: режим удаления и правила сортировки."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.config import (
    DEFAULT_CATEGORIES,
    app_data_dir,
    history_path,
    normalize_categories,
    save_settings,
    settings_path,
)
from core.rules import duplicates, split_extensions

if TYPE_CHECKING:
    from ui.main_window import MainWindow


class SettingsTab(QWidget):
    def __init__(self, window: "MainWindow") -> None:
        super().__init__()
        self.window = window
        self._build()
        self._load_rules()

    # --- интерфейс ------------------------------------------------------
    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        delete_group = QGroupBox("Удаление файлов")
        delete_layout = QVBoxLayout(delete_group)
        self.recycle_radio = QRadioButton("Перемещать в Корзину — можно восстановить")
        self.permanent_radio = QRadioButton(
            "Удалять безвозвратно — восстановить нельзя"
        )
        if self.window.settings.get("delete_mode") == "permanent":
            self.permanent_radio.setChecked(True)
        else:
            self.recycle_radio.setChecked(True)
        self.recycle_radio.toggled.connect(self._on_mode_changed)
        self.mode_hint = QLabel()
        self.mode_hint.setObjectName("Muted")
        delete_layout.addWidget(self.recycle_radio)
        delete_layout.addWidget(self.permanent_radio)
        delete_layout.addWidget(self.mode_hint)
        layout.addWidget(delete_group)
        self._update_mode_hint()

        rules_group = QGroupBox("Правила сортировки")
        rules_layout = QVBoxLayout(rules_group)
        self.rules = QTableWidget(0, 2)
        self.rules.setHorizontalHeaderLabels(["Категория", "Расширения (через запятую)"])
        self.rules.verticalHeader().setVisible(False)
        self.rules.verticalHeader().setDefaultSectionSize(30)
        self.rules.setMinimumHeight(250)
        self.rules.setAlternatingRowColors(True)
        self.rules.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        header = self.rules.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        rules_layout.addWidget(self.rules, 1)

        rules_buttons = QHBoxLayout()
        add_btn = QPushButton("Добавить категорию")
        add_btn.clicked.connect(self._add_category)
        remove_btn = QPushButton("Удалить категорию")
        remove_btn.clicked.connect(self._remove_category)
        save_btn = QPushButton("Сохранить правила")
        save_btn.setProperty("class", "primary")
        save_btn.clicked.connect(self._save_rules)
        reset_btn = QPushButton("Сбросить к умолчаниям")
        reset_btn.clicked.connect(self._reset_rules)
        rules_buttons.addWidget(add_btn)
        rules_buttons.addWidget(remove_btn)
        rules_buttons.addStretch(1)
        rules_buttons.addWidget(reset_btn)
        rules_buttons.addWidget(save_btn)
        rules_layout.addLayout(rules_buttons)
        layout.addWidget(rules_group, 1)

        info_group = QGroupBox("Данные приложения")
        info_layout = QVBoxLayout(info_group)
        self.data_label = QLabel(
            f"Настройки: {settings_path()}\n"
            f"Журнал операций: {history_path()}\n"
            f"Папка данных: {app_data_dir()}"
        )
        self.data_label.setObjectName("Muted")
        self.data_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        open_btn = QPushButton("Открыть папку данных")
        open_btn.clicked.connect(self._open_data_dir)
        info_layout.addWidget(self.data_label)
        info_layout.addWidget(open_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(info_group)

    # --- правила --------------------------------------------------------
    def _load_rules(self) -> None:
        categories = self.window.settings["categories"]
        self.rules.setRowCount(0)
        for name, extensions in categories.items():
            self._append_row(name, ", ".join(extensions))

    def _append_row(self, name: str, extensions: str) -> None:
        row = self.rules.rowCount()
        self.rules.insertRow(row)
        self.rules.setItem(row, 0, QTableWidgetItem(name))
        self.rules.setItem(row, 1, QTableWidgetItem(extensions))

    def _add_category(self) -> None:
        self._append_row("Новая категория", "")
        self.rules.setCurrentCell(self.rules.rowCount() - 1, 0)
        self.rules.editItem(self.rules.currentItem())

    def _remove_category(self) -> None:
        row = self.rules.currentRow()
        if row < 0:
            QMessageBox.information(self, "FSShelf", "Выберите категорию в таблице.")
            return
        item = self.rules.item(row, 0)
        name = item.text().strip() if item else ""
        if name == "Другое":
            QMessageBox.information(
                self, "FSShelf", "Категорию «Другое» удалить нельзя: в неё попадают остальные файлы."
            )
            return
        self.rules.removeRow(row)

    def _save_rules(self) -> None:
        categories: dict[str, list[str]] = {}
        for row in range(self.rules.rowCount()):
            name_item = self.rules.item(row, 0)
            extensions_item = self.rules.item(row, 1)
            name = name_item.text().strip() if name_item else ""
            if not name:
                continue
            if name in categories:
                QMessageBox.warning(
                    self, "FSShelf", f"Категория «{name}» встречается дважды."
                )
                return
            categories[name] = split_extensions(
                extensions_item.text() if extensions_item else ""
            )

        if not categories:
            QMessageBox.warning(self, "FSShelf", "Нужна хотя бы одна категория.")
            return

        normalized = normalize_categories(categories)
        clashes = duplicates(normalized)
        if clashes:
            lines = [
                f"{ext} — {', '.join(names)}" for ext, names in sorted(clashes.items())
            ]
            QMessageBox.warning(
                self,
                "FSShelf",
                "Одно расширение назначено нескольким категориям:\n\n"
                + "\n".join(lines)
                + "\n\nОставьте расширение только в одной категории.",
            )
            return

        settings = dict(self.window.settings)
        settings["categories"] = normalized
        self.window.apply_settings(settings)
        self.window.clean_tab.rebuild_type_filters()
        self._load_rules()
        QMessageBox.information(self, "FSShelf", "Правила сохранены.")

    def _reset_rules(self) -> None:
        answer = QMessageBox.question(
            self,
            "Сброс правил",
            "Вернуть стандартный набор категорий и расширений?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        settings = dict(self.window.settings)
        settings["categories"] = {
            name: list(exts) for name, exts in DEFAULT_CATEGORIES.items()
        }
        self.window.apply_settings(settings)
        self.window.clean_tab.rebuild_type_filters()
        self._load_rules()

    # --- режим удаления -------------------------------------------------
    def _on_mode_changed(self, checked: bool) -> None:
        if not checked:
            return
        mode = "recycle" if self.recycle_radio.isChecked() else "permanent"
        self.window.settings["delete_mode"] = mode
        save_settings(self.window.settings)
        self._update_mode_hint()
        self.window.statusBar().showMessage(
            "Режим удаления: " + ("Корзина" if mode == "recycle" else "безвозвратно")
        )

    def _update_mode_hint(self) -> None:
        if self.recycle_radio.isChecked():
            self.mode_hint.setText(
                "Файлы попадают в Корзину: место освобождается после её очистки."
            )
            self.mode_hint.setObjectName("Muted")
        else:
            self.mode_hint.setText(
                "Внимание: файлы удаляются с диска сразу, без возможности восстановления."
            )
            self.mode_hint.setObjectName("Danger")
        self.mode_hint.style().unpolish(self.mode_hint)
        self.mode_hint.style().polish(self.mode_hint)

    # --- прочее ---------------------------------------------------------
    def _open_data_dir(self) -> None:
        try:
            os.startfile(str(app_data_dir()))  # noqa: S606 - Windows
        except OSError as exc:
            QMessageBox.warning(self, "FSShelf", f"Не удалось открыть папку:\n{exc}")
