"""Журнал операций и откат последней сортировки."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

from .config import history_path
from .sorter import undo_moves


def record(kind: str, items: list[dict], extra: dict | None = None) -> str:
    """Дописывает партию операций в журнал и возвращает её идентификатор."""
    batch_id = uuid.uuid4().hex[:12]
    entry = {
        "id": batch_id,
        "ts": time.time(),
        "kind": kind,
        "items": items,
        "extra": extra or {},
    }
    path = history_path()
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return batch_id


def read_entries() -> list[dict]:
    path = history_path()
    if not path.exists():
        return []
    entries: list[dict] = []
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if isinstance(entry, dict):
                    entries.append(entry)
    except OSError:
        return []
    return entries


def last_undoable_sort() -> dict | None:
    """Последняя партия сортировки, которую ещё не отменяли."""
    entries = read_entries()
    undone = {
        entry.get("extra", {}).get("batch_id")
        for entry in entries
        if entry.get("kind") == "undo"
    }
    for entry in reversed(entries):
        if entry.get("kind") != "sort":
            continue
        if entry.get("id") in undone:
            continue
        if entry.get("items"):
            return entry
    return None


def undo_batch(batch: dict) -> tuple[list[Path], list[tuple[Path, str]]]:
    restored, problems = undo_moves(batch.get("items", []))
    if restored:
        record(
            "undo",
            [{"src": str(path), "dst": ""} for path in restored],
            {"batch_id": batch.get("id")},
        )
    return restored, problems
