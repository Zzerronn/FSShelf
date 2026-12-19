"""Вкладка очистки: фильтры по возрасту, типу и размеру, удаление в Корзину."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDoubleSpinBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.cleaner import Candidate, delete_files, scan_candidates
from core.history import record
from core.utils import human_size, human_time
from ui.workers import Worker

if TYPE_CHECKING:
    from ui.main_window import MainWindow


class CleanTab(QWidget):
    def __init__(self, window: "MainWindow") -> None:
        super().__init__()
        self.window = window
        self.candidates: list[Candidate] = []
        self._worker: Worker | None = None
        self._filling = False
        self._generation = 0
        self._scanned = False
        self._build()
        self.window.source_changed.connect(self._on_source_changed)
        self._update_summary()

    def _on_source_changed(self, _path: str) -> None:
        self._generation += 1
        self._scanned = False
        self.candidates = []
        self._filling = True
        self.table.setRowCount(0)
        self._filling = False
        self._update_summary()

    # --- интерфейс ------------------------------------------------------
    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        filters = QGroupBox("Фильтры удаления")
        grid = QGridLayout(filters)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)

        grid.addWidget(QLabel("Старше, дней:"), 0, 0)
        days_row = QHBoxLayout()
        self.days = QSpinBox()
        self.days.setRange(0, 3650)
        self.days.setSpecialValueText("любой возраст")
        self.days.setValue(int(self.window.settings.get("cleanup_days", 30)))
        days_row.addWidget(self.days)
        for preset in (7, 30, 90):
            button = QPushButton(f"{preset} дн.")
            button.setFixedWidth(64)
            button.clicked.connect(lambda _checked=False, value=preset: self.days.setValue(value))
            days_row.addWidget(button)
        days_row.addStretch(1)
        grid.addLayout(days_row, 0, 1)

        grid.addWidget(QLabel("Минимальный размер:"), 1, 0)
        self.min_size = QDoubleSpinBox()
        self.min_size.setRange(0, 102400)
        self.min_size.setDecimals(1)
        self.min_size.setSuffix(" МБ")
        self.min_size.setSpecialValueText("любой")
        self.min_size.setValue(float(self.window.settings.get("cleanup_min_size_mb", 0)))
        self.min_size.setMaximumWidth(160)
        grid.addWidget(self.min_size, 1, 1, alignment=Qt.AlignmentFlag.AlignLeft)

        grid.addWidget(QLabel("Типы файлов:"), 2, 0, alignment=Qt.AlignmentFlag.AlignTop)
        types_widget = QWidget()
        self.types_layout = QGridLayout(types_widget)
        self.types_layout.setContentsMargins(0, 0, 0, 0)
        self.types_layout.setHorizontalSpacing(18)
        self.types_layout.setVerticalSpacing(6)
        grid.addWidget(types_widget, 2, 1)

        self.temp_box = QCheckBox("Незавершённые загрузки (.tmp, .part, .crdownload)")
        grid.addWidget(self.temp_box, 3, 1, alignment=Qt.AlignmentFlag.AlignLeft)

        layout.addWidget(filters)
        self._build_type_filters()

        actions = QHBoxLayout()
        self.find_btn = QPushButton("Найти файлы")
        self.find_btn.setProperty("class", "primary")
        self.find_btn.clicked.connect(self._scan)
        self.select_all_btn = QPushButton("Выбрать всё")
        self.select_all_btn.clicked.connect(lambda: self._select_all(True))
        self.select_none_btn = QPushButton("Снять всё")
        self.select_none_btn.clicked.connect(lambda: self._select_all(False))
        self.delete_btn = QPushButton("Удалить выбранные…")
        self.delete_btn.setProperty("class", "danger")
        self.delete_btn.clicked.connect(self._delete)
        actions.addWidget(self.find_btn)
        actions.addWidget(self.select_all_btn)
        actions.addWidget(self.select_none_btn)
        actions.addStretch(1)
        actions.addWidget(self.delete_btn)
        layout.addLayout(actions)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["", "Файл", "Тип", "Размер", "Изменён"])
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(0, 34)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.table, 1)

        self.summary = QLabel("Задайте фильтры и нажмите «Найти файлы»")
        self.summary.setObjectName("Muted")
        layout.addWidget(self.summary)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

    def _build_type_filters(self) -> None:
        while self.types_layout.count():
            item = self.types_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.type_boxes: dict[str, QCheckBox] = {}

        selected = set(self.window.settings.get("cleanup_categories", []))
        names = [name for name in self.window.settings["categories"] if name != "Другое"]
        names.append("Другое")
        for index, name in enumerate(names):
            box = QCheckBox(name)
            box.setChecked(name in selected)
            self.types_layout.addWidget(box, index // 4, index % 4)
            self.type_boxes[name] = box

    def rebuild_type_filters(self) -> None:
        self._build_type_filters()

    # --- поиск ----------------------------------------------------------
    def refresh(self) -> None:
        """Повторяет поиск, если он уже выполнялся; иначе просто ждёт «Найти файлы»."""
        if not self._scanned or self._worker is not None:
            return
        if not self.temp_box.isChecked() and not any(
            box.isChecked() for box in self.type_boxes.values()
        ):
            return
        self._scan()

    def _scan(self) -> None:
        if self._worker is not None:
            return
        source = self.window.source_dir()
        selected = {name for name, box in self.type_boxes.items() if box.isChecked()}
        include_temp = self.temp_box.isChecked()
        if not selected and not include_temp:
            QMessageBox.information(self, "FSShelf", "Отметьте хотя бы один тип файлов.")
            return
        self._scanned = True

        days = self.days.value()
        min_mb = self.min_size.value()
        categories = self.window.settings["categories"]

        self.window.settings["cleanup_days"] = days
        self.window.settings["cleanup_min_size_mb"] = min_mb
        self.window.settings["cleanup_categories"] = sorted(selected)

        def task(progress):
            return scan_candidates(
                source,
                categories,
                older_than_days=days,
                categories_filter=selected,
                min_size_mb=min_mb,
                include_temp=include_temp,
            )

        self._run(task, self._show_candidates)

    def _show_candidates(self, candidates: list[Candidate]) -> None:
        self.candidates = list(candidates)
        self._filling = True
        self.table.setRowCount(0)
        for candidate in self.candidates:
            row = self.table.rowCount()
            self.table.insertRow(row)

            check_item = QTableWidgetItem("")
            check_item.setFlags(
                Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable
            )
            check_item.setCheckState(Qt.CheckState.Checked)
            self.table.setItem(row, 0, check_item)

            name_item = QTableWidgetItem(candidate.path.name)
            name_item.setToolTip(str(candidate.path))
            type_item = QTableWidgetItem(candidate.category)
            size_item = QTableWidgetItem(human_size(candidate.size))
            size_item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            date_item = QTableWidgetItem(human_time(candidate.mtime))
            date_item.setToolTip(str(candidate.path.parent))

            self.table.setItem(row, 1, name_item)
            self.table.setItem(row, 2, type_item)
            self.table.setItem(row, 3, size_item)
            self.table.setItem(row, 4, date_item)

        self._filling = False
        self._update_summary()

    # --- выбор и удаление ----------------------------------------------
    def _checked(self) -> list[Candidate]:
        chosen: list[Candidate] = []
        for row, candidate in enumerate(self.candidates):
            item = self.table.item(row, 0)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                chosen.append(candidate)
        return chosen

    def _select_all(self, checked: bool) -> None:
        self._filling = True
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for row in range(len(self.candidates)):
            item = self.table.item(row, 0)
            if item is not None:
                item.setCheckState(state)
        self._filling = False
        self._update_summary()

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if self._filling or item.column() != 0:
            return
        self._update_summary()

    def _update_summary(self) -> None:
        total_size = sum(candidate.size for candidate in self.candidates)
        chosen = self._checked() if self.candidates else []
        chosen_size = sum(candidate.size for candidate in chosen)
        if not self.candidates:
            self.summary.setText("Задайте фильтры и нажмите «Найти файлы»")
        else:
            self.summary.setText(
                f"Найдено: {len(self.candidates)} · {human_size(total_size)}"
                f"        Выбрано: {len(chosen)} · {human_size(chosen_size)}"
            )
        self.delete_btn.setEnabled(bool(chosen) and self._worker is None)

    def _delete(self) -> None:
        chosen = self._checked()
        if not chosen:
            QMessageBox.information(self, "FSShelf", "Не выбрано ни одного файла.")
            return

        mode = self.window.settings.get("delete_mode", "recycle")
        total = sum(candidate.size for candidate in chosen)
        if mode == "recycle":
            question = (
                f"Переместить {len(chosen)} файлов ({human_size(total)}) в Корзину?"
            )
        else:
            question = (
                f"Удалить {len(chosen)} файлов ({human_size(total)}) БЕЗВОЗВРАТНО?"
            )

        answer = QMessageBox.warning(
            self,
            "Удаление",
            question,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        if mode == "permanent":
            again = QMessageBox.critical(
                self,
                "Безвозвратное удаление",
                "Файлы будут удалены навсегда, восстановить их не получится.\n"
                "Продолжить?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if again != QMessageBox.StandardButton.Yes:
                return

        paths = [candidate.path for candidate in chosen]
        source = self.window.source_dir()

        def task(progress):
            return delete_files(paths, mode=mode, guard_root=source)

        def done(result):
            deleted, problems = result
            if deleted:
                record(
                    "cleanup",
                    [{"src": str(path), "dst": ""} for path in deleted],
                    {"mode": mode},
                )
            self.window.statusBar().showMessage(
                f"Удалено: {len(deleted)} · ошибок: {len(problems)}"
            )
            box = QMessageBox(self)
            box.setWindowTitle("Удаление завершено")
            box.setIcon(QMessageBox.Icon.Information)
            box.setText(f"Удалено файлов: {len(deleted)}")
            if problems:
                box.setInformativeText(f"Не удалось удалить: {len(problems)}")
                box.setDetailedText(
                    "\n".join(f"{path} — {text}" for path, text in problems)
                )
            box.exec()
            self._scan()

        self._run(task, done)

    # --- служебное ------------------------------------------------------
    def _run(self, fn, on_done) -> None:
        if self._worker is not None:
            return
        self._set_busy(True)
        generation = self._generation
        worker = Worker(fn, self)
        worker.done.connect(
            lambda result: self._finish(worker, on_done, result, generation)
        )
        worker.failed.connect(lambda message: self._fail(worker, message))
        self._worker = worker
        worker.start()

    def _finish(self, worker: Worker, on_done, result, generation: int) -> None:
        worker.deleteLater()
        self._worker = None
        self._set_busy(False)
        if generation != self._generation:
            return
        on_done(result)

    def _fail(self, worker: Worker, message: str) -> None:
        worker.deleteLater()
        self._worker = None
        self._set_busy(False)
        QMessageBox.critical(self, "FSShelf", f"Операция не выполнена:\n{message}")

    def _set_busy(self, busy: bool) -> None:
        self.find_btn.setEnabled(not busy)
        self.select_all_btn.setEnabled(not busy)
        self.select_none_btn.setEnabled(not busy)
        self.delete_btn.setEnabled(not busy and bool(self._checked()))
        self.temp_box.setEnabled(not busy)
        for box in self.type_boxes.values():
            box.setEnabled(not busy)
