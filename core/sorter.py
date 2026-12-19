"""Сканирование папки и безопасное перемещение файлов по категориям."""

from __future__ import annotations

import os
import shutil
import stat
from dataclasses import dataclass, field
from pathlib import Path

from .rules import category_for, extension_map, is_temp_file


@dataclass
class MoveItem:
    src: Path
    dst: Path
    category: str
    size: int = 0


@dataclass
class Skipped:
    path: Path
    reason: str


@dataclass
class SortReport:
    moved: list[MoveItem] = field(default_factory=list)
    errors: list[tuple[MoveItem, str]] = field(default_factory=list)
    skipped: list[Skipped] = field(default_factory=list)


def is_hidden(path: Path) -> bool:
    try:
        attrs = path.stat().st_file_attributes
    except (AttributeError, OSError):
        return path.name.startswith(".")
    return bool(attrs & (stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM))


def scan_source(source: Path, skip_incomplete: bool = True) -> tuple[list[Path], list[Skipped]]:
    """Возвращает файлы верхнего уровня папки (без рекурсии) и список пропусков."""
    source = Path(source)
    files: list[Path] = []
    skipped: list[Skipped] = []

    if not source.is_dir():
        return files, skipped

    try:
        entries = sorted(source.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return files, skipped

    for entry in entries:
        try:
            if entry.is_symlink() or not entry.is_file():
                continue
        except OSError:
            continue
        if is_hidden(entry):
            skipped.append(Skipped(entry, "скрытый или системный файл"))
            continue
        if skip_incomplete and is_temp_file(entry):
            skipped.append(Skipped(entry, "незавершённая загрузка"))
            continue
        files.append(entry)

    return files, skipped


def unique_destination(dst: Path, reserved: set[Path] | None = None) -> Path:
    """Подбирает свободное имя: 'файл (1).pdf', 'файл (2).pdf' и т.д."""
    reserved = reserved or set()
    candidate = dst
    index = 1
    while candidate.exists() or candidate in reserved:
        candidate = dst.with_name(f"{dst.stem} ({index}){dst.suffix}")
        index += 1
    return candidate


def plan_moves(
    source: Path,
    files: list[Path],
    categories: dict[str, list[str]],
    skip_incomplete: bool = True,
) -> list[MoveItem]:
    """Строит план перемещений, не трогая файловую систему."""
    source = Path(source)
    mapping = extension_map(categories)
    reserved: set[Path] = set()
    items: list[MoveItem] = []

    for path in files:
        if skip_incomplete and is_temp_file(path):
            continue
        category = category_for(path.name, mapping)
        try:
            size = path.stat().st_size
        except OSError:
            size = 0
        dst = unique_destination(source / category / path.name, reserved)
        reserved.add(dst)
        items.append(MoveItem(src=path, dst=dst, category=category, size=size))

    return items


def execute_moves(
    items: list[MoveItem],
    progress=None,
) -> tuple[list[MoveItem], list[tuple[MoveItem, str]]]:
    """Перемещает файлы. Возвращает (перемещённые, ошибки)."""
    moved: list[MoveItem] = []
    errors: list[tuple[MoveItem, str]] = []
    total = len(items)

    for index, item in enumerate(items, 1):
        try:
            item.dst.parent.mkdir(parents=True, exist_ok=True)
            if item.dst.exists():
                item.dst = unique_destination(item.dst, set())
            shutil.move(str(item.src), str(item.dst))
            moved.append(item)
        except OSError as exc:
            errors.append((item, str(exc)))
        if progress is not None:
            progress(index, total)

    return moved, errors


def undo_moves(items: list[dict]) -> tuple[list[Path], list[tuple[Path, str]]]:
    """Возвращает файлы на исходные места по записям журнала."""
    restored: list[Path] = []
    problems: list[tuple[Path, str]] = []

    for record in reversed(items):
        src = Path(record.get("src", ""))
        dst = Path(record.get("dst", ""))
        if not dst or not src:
            continue
        if not dst.exists():
            problems.append((dst, "файл уже перемещён или удалён"))
            continue
        if src.exists():
            problems.append((src, "на исходном месте уже есть файл"))
            continue
        try:
            src.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dst), str(src))
            restored.append(src)
        except OSError as exc:
            problems.append((dst, str(exc)))

    return restored, problems


def category_dirs(source: Path, categories: dict[str, list[str]]) -> list[Path]:
    return [Path(source) / name for name in categories]
