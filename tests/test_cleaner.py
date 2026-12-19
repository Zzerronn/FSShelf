"""Тесты фильтров очистки и защиты при удалении."""

from __future__ import annotations

import os
import time

import pytest

from core.cleaner import delete_files, is_within, scan_candidates

CATEGORIES = {"Документы": [".pdf"], "Архивы": [".zip"], "Другое": []}


@pytest.fixture()
def tree(tmp_path):
    root = tmp_path / "Downloads"
    (root / "Архивы").mkdir(parents=True)
    (root / "Документы").mkdir()
    old = time.time() - 40 * 86400

    old_zip = root / "Архивы" / "old.zip"
    old_zip.write_bytes(b"x" * 4096)
    os.utime(old_zip, (old, old))

    fresh_pdf = root / "Документы" / "fresh.pdf"
    fresh_pdf.write_bytes(b"x" * 10)

    temp = root / "part.crdownload"
    temp.write_bytes(b"x")
    os.utime(temp, (old, old))
    return root


def test_scan_age_and_category(tree):
    found = scan_candidates(
        tree, CATEGORIES, older_than_days=30, categories_filter={"Архивы"}
    )
    assert [item.path.name for item in found] == ["old.zip"]


def test_scan_respects_recursive_tree(tree):
    found = scan_candidates(
        tree, CATEGORIES, older_than_days=0, categories_filter={"Документы"}
    )
    assert [item.path.name for item in found] == ["fresh.pdf"]


def test_scan_min_size(tree):
    found = scan_candidates(
        tree,
        CATEGORIES,
        older_than_days=0,
        categories_filter={"Архивы", "Документы"},
        min_size_mb=0.001,
    )
    assert [item.path.name for item in found] == ["old.zip"]


def test_scan_temp_files_need_flag(tree):
    without = scan_candidates(
        tree, CATEGORIES, older_than_days=30, categories_filter={"Архивы"}
    )
    assert "part.crdownload" not in {item.path.name for item in without}

    with_temp = scan_candidates(
        tree,
        CATEGORIES,
        older_than_days=30,
        categories_filter={"Архивы"},
        include_temp=True,
    )
    assert "part.crdownload" in {item.path.name for item in with_temp}


def test_is_within(tmp_path):
    root = tmp_path / "a"
    root.mkdir()
    inside = root / "f.txt"
    inside.write_text("x", encoding="utf-8")
    outside = tmp_path / "b.txt"
    outside.write_text("x", encoding="utf-8")

    assert is_within(inside, root)
    assert not is_within(outside, root)


def test_delete_guard_and_permanent(tree, tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("x", encoding="utf-8")
    deleted, failed = delete_files([outside], mode="permanent", guard_root=tree)
    assert not deleted
    assert failed and "вне" in failed[0][1]
    assert outside.exists()

    target = tree / "Документы" / "fresh.pdf"
    deleted, failed = delete_files([target], mode="permanent", guard_root=tree)
    assert deleted == [target]
    assert not failed
    assert not target.exists()
