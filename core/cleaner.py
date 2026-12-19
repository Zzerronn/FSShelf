"""Поиск файлов-кандидатов на удаление и безопасное удаление."""

from __future__ import annotations

import ctypes
import os
import time
from dataclasses import dataclass
from pathlib import Path

from .rules import TEMP_CATEGORY, category_for, extension_map, is_temp_file


@dataclass
class Candidate:
    path: Path
    size: int
    mtime: float
    category: str
    extension: str


def is_within(path: Path | str, root: Path | str) -> bool:
    try:
        Path(path).resolve().relative_to(Path(root).resolve())
        return True
    except (OSError, ValueError):
        return False


def scan_candidates(
    source: Path,
    categories: dict[str, list[str]],
    older_than_days: int = 0,
    categories_filter: set[str] | None = None,
    min_size_mb: float = 0,
    include_temp: bool = False,
    now: float | None = None,
) -> list[Candidate]:
    """Ищет файлы в папке и её подпапках по возрасту, типу и размеру."""
    source = Path(source)
    result: list[Candidate] = []
    if not source.is_dir():
        return result

    mapping = extension_map(categories)
    cutoff = None
    if older_than_days and older_than_days > 0:
        cutoff = (now if now is not None else time.time()) - older_than_days * 86400
    min_bytes = max(0.0, float(min_size_mb)) * 1024 * 1024

    for root, dirs, files in os.walk(source, followlinks=False):
        root_path = Path(root)
        dirs[:] = [
            name for name in dirs
            if not name.startswith(".") and not (root_path / name).is_symlink()
        ]
        for name in files:
            path = root_path / name
            try:
                if path.is_symlink() or not path.is_file():
                    continue
                info = path.stat()
            except OSError:
                continue

            temp = is_temp_file(path)
            if temp and not include_temp:
                continue
            category = TEMP_CATEGORY if temp else category_for(name, mapping)

            if not temp and categories_filter is not None and category not in categories_filter:
                continue
            if cutoff is not None and info.st_mtime > cutoff:
                continue
            if min_bytes > 0 and info.st_size < min_bytes:
                continue

            result.append(
                Candidate(
                    path=path,
                    size=info.st_size,
                    mtime=info.st_mtime,
                    category=category,
                    extension=path.suffix.lower(),
                )
            )

    result.sort(key=lambda item: item.mtime)
    return result


class _SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p),
        ("wFunc", ctypes.c_uint),
        ("pFrom", ctypes.c_wchar_p),
        ("pTo", ctypes.c_wchar_p),
        ("fFlags", ctypes.c_ushort),
        ("fAnyOperationsAborted", ctypes.c_int),
        ("hNameMappings", ctypes.c_void_p),
        ("lpszProgressTitle", ctypes.c_wchar_p),
    ]


_FO_DELETE = 3
_FOF_ALLOWUNDO = 0x0040
_FOF_NOCONFIRMATION = 0x0010
_FOF_SILENT = 0x0004
_FOF_NOERRORUI = 0x0400


def _recycle_batch(paths: list[Path]) -> tuple[list[Path], list[tuple[Path, str]]]:
    try:
        shell32 = ctypes.windll.shell32
    except AttributeError:
        return [], [(path, "Корзина доступна только в Windows") for path in paths]

    payload = "\0".join(str(path) for path in paths) + "\0\0"
    operation = _SHFILEOPSTRUCTW()
    operation.wFunc = _FO_DELETE
    operation.pFrom = payload
    operation.pTo = None
    operation.fFlags = _FOF_ALLOWUNDO | _FOF_NOCONFIRMATION | _FOF_SILENT | _FOF_NOERRORUI

    result = shell32.SHFileOperationW(ctypes.byref(operation))
    if result == 0 and not operation.fAnyOperationsAborted:
        return list(paths), []
    return [], [(path, f"не удалось переместить в корзину (код {result})") for path in paths]


def recycle(paths: list[Path]) -> tuple[list[Path], list[tuple[Path, str]]]:
    """Перемещает файлы в Корзину. При сбое пакета пробует каждый файл отдельно."""
    existing = [Path(path) for path in paths if Path(path).is_file()]
    if not existing:
        return [], []

    deleted, failed = _recycle_batch(existing)
    if failed and len(existing) > 1:
        deleted, failed = [], []
        for path in existing:
            batch_deleted, batch_failed = _recycle_batch([path])
            deleted.extend(batch_deleted)
            failed.extend(batch_failed)
    return deleted, failed


def delete_permanently(paths: list[Path]) -> tuple[list[Path], list[tuple[Path, str]]]:
    deleted: list[Path] = []
    failed: list[tuple[Path, str]] = []
    for path in paths:
        try:
            Path(path).unlink()
            deleted.append(Path(path))
        except OSError as exc:
            failed.append((Path(path), str(exc)))
    return deleted, failed


def delete_files(
    paths: list[Path],
    mode: str = "recycle",
    guard_root: Path | None = None,
) -> tuple[list[Path], list[tuple[Path, str]]]:
    """Удаляет файлы с проверкой, что они лежат внутри разрешённой папки."""
    allowed: list[Path] = []
    failed: list[tuple[Path, str]] = []

    for path in paths:
        path = Path(path)
        if guard_root is not None and not is_within(path, guard_root):
            failed.append((path, "файл вне выбранной папки"))
            continue
        if not path.is_file() or path.is_symlink():
            failed.append((path, "файл не найден"))
            continue
        allowed.append(path)

    if not allowed:
        return [], failed

    if mode == "permanent":
        deleted, errors = delete_permanently(allowed)
    else:
        deleted, errors = recycle(allowed)
    return deleted, failed + errors
