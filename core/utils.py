"""Небольшие вспомогательные функции форматирования."""

from __future__ import annotations

import datetime as _dt
from pathlib import Path


def human_size(size: int | float) -> str:
    value = float(size)
    for unit in ("Б", "КБ", "МБ", "ГБ", "ТБ"):
        if value < 1024 or unit == "ТБ":
            if unit == "Б":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} ТБ"


def human_time(timestamp: float) -> str:
    try:
        return _dt.datetime.fromtimestamp(timestamp).strftime("%d.%m.%Y %H:%M")
    except (OSError, OverflowError, ValueError):
        return "—"


def human_date(timestamp: float) -> str:
    try:
        return _dt.datetime.fromtimestamp(timestamp).strftime("%d.%m.%Y")
    except (OSError, OverflowError, ValueError):
        return "—"


def shorten_path(path: Path | str, limit: int = 70) -> str:
    text = str(path)
    if len(text) <= limit:
        return text
    keep = max(12, limit - 3)
    head = text[: keep // 3]
    tail = text[-(keep - len(head)) :]
    return f"{head}…{tail}"
