"""Тесты журнала операций и отката."""

from __future__ import annotations

import pytest

import core.history as history


@pytest.fixture()
def journal(tmp_path, monkeypatch):
    path = tmp_path / "history.jsonl"
    monkeypatch.setattr(history, "history_path", lambda: path)
    return path


def test_record_and_read(journal):
    batch_id = history.record("sort", [{"src": "a", "dst": "b"}])
    entries = history.read_entries()
    assert entries[0]["id"] == batch_id
    assert entries[0]["kind"] == "sort"
    assert entries[0]["items"] == [{"src": "a", "dst": "b"}]


def test_last_undoable_sort(journal):
    first = history.record("sort", [{"src": "a", "dst": "b"}])
    second = history.record("sort", [{"src": "c", "dst": "d"}])

    assert history.last_undoable_sort()["id"] == second
    history.record("undo", [], {"batch_id": second})
    assert history.last_undoable_sort()["id"] == first


def test_undo_batch_restores_files(journal, tmp_path):
    src = tmp_path / "file.txt"
    dst_dir = tmp_path / "Документы"
    dst_dir.mkdir()
    dst = dst_dir / "file.txt"
    src.write_text("data", encoding="utf-8")
    dst.write_text("data", encoding="utf-8")
    src.unlink()

    history.record("sort", [{"src": str(src), "dst": str(dst)}])
    batch = history.last_undoable_sort()

    restored, problems = history.undo_batch(batch)
    assert not problems
    assert restored == [src]
    assert src.exists()
    assert not dst.exists()
    assert history.last_undoable_sort() is None
