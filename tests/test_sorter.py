"""Тесты сканирования, планирования и перемещения файлов."""

from __future__ import annotations

import ctypes
import os

import pytest

from core.sorter import (
    execute_moves,
    plan_moves,
    scan_source,
    undo_moves,
    unique_destination,
)

CATEGORIES = {"Документы": [".pdf"], "Архивы": [".zip"], "Другое": []}


@pytest.fixture()
def source(tmp_path):
    root = tmp_path / "Downloads"
    root.mkdir()
    (root / "report.pdf").write_text("x", encoding="utf-8")
    (root / "backup.zip").write_bytes(b"z" * 100)
    (root / "notes.xyz").write_text("x", encoding="utf-8")
    (root / "video.mp4.crdownload").write_text("x", encoding="utf-8")
    sub = root / "Документы"
    sub.mkdir()
    (sub / "inner.pdf").write_text("x", encoding="utf-8")
    return root


def test_scan_source_skips_temp_and_dirs(source):
    files, skipped = scan_source(source)
    names = {path.name for path in files}
    assert names == {"report.pdf", "backup.zip", "notes.xyz"}
    assert any(item.path.name == "video.mp4.crdownload" for item in skipped)


def test_scan_source_keeps_temp_when_disabled(source):
    files, _ = scan_source(source, skip_incomplete=False)
    names = {path.name for path in files}
    assert "video.mp4.crdownload" in names


@pytest.mark.skipif(os.name != "nt", reason="атрибуты файлов Windows")
def test_scan_source_skips_hidden(source):
    hidden = source / "secret.txt"
    hidden.write_text("x", encoding="utf-8")
    ctypes.windll.kernel32.SetFileAttributesW(str(hidden), 0x2)
    files, skipped = scan_source(source)
    assert hidden not in files
    assert any(item.path.name == "secret.txt" for item in skipped)


def test_plan_moves_categories(source):
    files, _ = scan_source(source)
    items = plan_moves(source, files, CATEGORIES)
    by_name = {item.src.name: item for item in items}
    assert by_name["report.pdf"].category == "Документы"
    assert by_name["backup.zip"].category == "Архивы"
    assert by_name["notes.xyz"].category == "Другое"
    assert by_name["report.pdf"].dst == source / "Документы" / "report.pdf"


def test_plan_moves_collision(source):
    (source / "Документы" / "report.pdf").write_text("old", encoding="utf-8")
    files, _ = scan_source(source)
    items = plan_moves(source, files, CATEGORIES)
    item = next(entry for entry in items if entry.src.name == "report.pdf")
    assert item.dst.name == "report (1).pdf"


def test_unique_destination_respects_reserved(tmp_path):
    target = tmp_path / "file.txt"
    target.write_text("x", encoding="utf-8")
    reserved = {tmp_path / "file (1).txt"}
    assert unique_destination(target, reserved).name == "file (2).txt"


def test_execute_and_undo(source):
    files, _ = scan_source(source)
    items = plan_moves(source, files, CATEGORIES)
    moved, errors = execute_moves(items)

    assert not errors
    assert len(moved) == 3
    assert (source / "Документы" / "report.pdf").exists()
    assert not (source / "report.pdf").exists()

    records = [{"src": str(item.src), "dst": str(item.dst)} for item in moved]
    restored, problems = undo_moves(records)
    assert not problems
    assert len(restored) == 3
    assert (source / "report.pdf").exists()
    assert not (source / "Документы" / "report.pdf").exists()


def test_undo_reports_conflict(source):
    files, _ = scan_source(source)
    items = [item for item in plan_moves(source, files, CATEGORIES) if item.src.name == "report.pdf"]
    moved, _ = execute_moves(items)
    (source / "report.pdf").write_text("new", encoding="utf-8")

    records = [{"src": str(item.src), "dst": str(item.dst)} for item in moved]
    restored, problems = undo_moves(records)
    assert not restored
    assert problems
