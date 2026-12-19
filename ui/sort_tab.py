"""Вкладка сортировки: предпросмотр плана и перемещение файлов."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.config import save_settings
from core.history import last_undoable_sort, record, undo_batch
from core.sorter import MoveItem, execute_moves, plan_moves, scan_source
from core.utils import human_size
from ui.workers import Worker

if TYPE_CHECKING:
    from ui.main_window import MainWindow


class SortTab(QWidget):
    def __init__(self, window: "MainWindow") -> None:
        super().__init__()
        self.window = window
        self.items: list[MoveItem] = []
        self._worker: Worker | None = None
        self._pending_reload = False
        self._build()
        self.window.source_changed.connect(self._on_source_changed)
        self.reload()

    def _on_source_changed(self, _path: str) -> None:
        self.items = []
        self.report.clear()
        self.reload()

    # --- интерфейс ------------------------------------------------------
    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        controls = QHBoxLayout()
        self.refresh_btn = QPushButton("Обновить предпросмотр")
        self.refresh_btn.clicked.connect(self.reload)
        self.sort_btn = QPushButton("Сортировать")
        self.sort_btn.setProperty("class", "primary")
        self.sort_btn.clicked.connect(self._sort)
        self.undo_btn = QPushButton("Отменить последнюю")
        self.undo_btn.clicked.connect(self._undo)
        self.skip_temp = QCheckBox("Пропускать незавершённые загрузки")
        self.skip_temp.setChecked(bool(self.window.settings.get("skip_incomplete", True)))
        self.skip_temp.toggled.connect(self._on_skip_changed)

        controls.addWidget(self.refresh_btn)
        controls.addWidget(self.sort_btn)
        controls.addWidget(self.undo_btn)
        controls.addStretch(1)
        controls.addWidget(self.skip_temp)
        layout.addLayout(controls)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Файл", "Категория", "Куда"])
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)

        self.summary = QLabel("Сканирую папку…")
        self.summary.setObjectName("Muted")
        layout.addWidget(self.summary)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        self.report = QPlainTextEdit()
        self.report.setReadOnly(True)
        self.report.setMaximumHeight(110)
        self.report.setPlaceholderText("Здесь появятся пропущенные файлы и ошибки")
        layout.addWidget(self.report)

    # --- предпросмотр ---------------------------------------------------
    def reload(self) -> None:
        source = self.window.source_dir()
        if self._worker is not None:
            self._pending_reload = True
            self.summary.setText(f"Сканирую {source} …")
            return
        skip_temp = self.skip_temp.isChecked()
        self.summary.setText(f"Сканирую {source} …")

        def task(progress):
            files, skipped = scan_source(source, skip_temp)
            items = plan_moves(source, files, self.window.settings["categories"], skip_temp)
            return items, skipped

        self._run(task, self._show_plan)

    def _show_plan(self, result) -> None:
        items, skipped = result
        self.items = items
        self.table.setRowCount(0)
        total = 0
        for item in items:
            row = self.table.rowCount()
            self.table.insertRow(row)
            name_item = QTableWidgetItem(item.src.name)
            name_item.setToolTip(str(item.src))
            category_item = QTableWidgetItem(item.category)
            destination_item = QTableWidgetItem(str(item.dst.parent))
            destination_item.setToolTip(str(item.dst))
            self.table.setItem(row, 0, name_item)
            self.table.setItem(row, 1, category_item)
            self.table.setItem(row, 2, destination_item)
            total += item.size

        self.sort_btn.setEnabled(bool(items))
        self.summary.setText(
            f"К сортировке: {len(items)} файлов · {human_size(total)}"
        )
        lines = [f"{s.path.name} — {s.reason}" for s in skipped]
        self.report.setPlainText("\n".join(lines))
        if lines:
            self.summary.setText(
                f"К сортировке: {len(items)} файлов · {human_size(total)}"
                f"   (пропущено: {len(lines)})"
            )

    # --- действия -------------------------------------------------------
    def _sort(self) -> None:
        if not self.items:
            QMessageBox.information(self, "FSShelf", "Нет файлов для сортировки.")
            return
        total = sum(item.size for item in self.items)
        answer = QMessageBox.question(
            self,
            "Сортировка",
            f"Переместить {len(self.items)} файлов ({human_size(total)})?\n"
            "Файлы будут разложены по подпапкам выбранной папки.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        items = list(self.items)
        self.progress.setVisible(True)
        self.progress.setRange(0, len(items))
        self.progress.setValue(0)

        def task(progress):
            return execute_moves(items, progress)

        def done(result):
            moved, errors = result
            if moved:
                record(
                    "sort",
                    [{"src": str(item.src), "dst": str(item.dst)} for item in moved],
                    {"source": str(self.window.source_dir())},
                )
            self.window.statusBar().showMessage(
                f"Перемещено: {len(moved)} · ошибок: {len(errors)}"
            )
            message = f"Перемещено файлов: {len(moved)}"
            if errors:
                message += f"\nОшибок: {len(errors)}"
                self.report.setPlainText(
                    "\n".join(f"{item.src.name} — {text}" for item, text in errors)
                )
            QMessageBox.information(self, "Сортировка завершена", message)
            self.reload()

        self._run(task, done)

    def _undo(self) -> None:
        batch = last_undoable_sort()
        if batch is None:
            QMessageBox.information(self, "FSShelf", "Нет сортировок для отмены.")
            return
        count = len(batch.get("items", []))
        answer = QMessageBox.question(
            self,
            "Отмена сортировки",
            f"Вернуть {count} файлов на исходные места?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        def task(progress):
            return undo_batch(batch)

        def done(result):
            restored, problems = result
            self.window.statusBar().showMessage(f"Возвращено файлов: {len(restored)}")
            message = f"Возвращено файлов: {len(restored)}"
            if problems:
                message += f"\nНе удалось вернуть: {len(problems)}"
                self.report.setPlainText(
                    "\n".join(f"{path.name} — {text}" for path, text in problems)
                )
            QMessageBox.information(self, "Отмена завершена", message)
            self.reload()

        self._run(task, done)

    def _on_skip_changed(self, checked: bool) -> None:
        self.window.settings["skip_incomplete"] = checked
        save_settings(self.window.settings)
        self.reload()

    # --- служебное ------------------------------------------------------
    def _run(self, fn, on_done) -> None:
        if self._worker is not None:
            return
        self._set_busy(True)
        worker = Worker(fn, self)
        worker.progress.connect(self._on_progress)
        worker.done.connect(lambda result: self._finish(worker, on_done, result))
        worker.failed.connect(lambda message: self._fail(worker, message))
        self._worker = worker
        worker.start()

    def _on_progress(self, current: int, total: int) -> None:
        if total > 1:
            self.progress.setVisible(True)
            self.progress.setRange(0, total)
            self.progress.setValue(current)

    def _finish(self, worker: Worker, on_done, result) -> None:
        worker.deleteLater()
        self._worker = None
        self.progress.setVisible(False)
        self._set_busy(False)
        on_done(result)
        if self._pending_reload:
            self._pending_reload = False
            self.reload()

    def _fail(self, worker: Worker, message: str) -> None:
        worker.deleteLater()
        self._worker = None
        self.progress.setVisible(False)
        self._set_busy(False)
        QMessageBox.critical(self, "FSShelf", f"Операция не выполнена:\n{message}")
        if self._pending_reload:
            self._pending_reload = False
            self.reload()

    def _set_busy(self, busy: bool) -> None:
        self.refresh_btn.setEnabled(not busy)
        self.undo_btn.setEnabled(not busy)
        self.skip_temp.setEnabled(not busy)
        self.sort_btn.setEnabled(not busy and bool(self.items))
