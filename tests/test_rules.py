"""Тесты правил сопоставления расширений."""

from core.rules import (
    category_for,
    duplicates,
    extension_map,
    is_temp_file,
    normalize_ext,
    split_extensions,
)


def test_normalize_ext():
    assert normalize_ext("PDF") == ".pdf"
    assert normalize_ext(" .JpG ") == ".jpg"
    assert normalize_ext("") == ""
    assert normalize_ext("a/b") == ""


def test_split_extensions():
    assert split_extensions("pdf, docx; .txt  png") == [".pdf", ".docx", ".txt", ".png"]
    assert split_extensions("") == []
    assert split_extensions(".zip,.zip") == [".zip"]


def test_extension_map_first_wins():
    mapping = extension_map({"A": [".pdf"], "B": [".pdf", ".zip"]})
    assert mapping[".pdf"] == "A"
    assert mapping[".zip"] == "B"


def test_category_for_multi_suffix():
    mapping = extension_map({"Архивы": [".gz", ".tar.gz"]})
    assert category_for("backup.tar.gz", mapping) == "Архивы"
    assert category_for("backup.gz", mapping) == "Архивы"
    assert category_for("noext", mapping) == "Другое"


def test_is_temp_file(tmp_path):
    assert is_temp_file(tmp_path / "movie.mp4.crdownload")
    assert is_temp_file(tmp_path / "data.part")
    assert not is_temp_file(tmp_path / "movie.mp4")


def test_duplicates():
    result = duplicates({"A": [".pdf"], "B": [".pdf", ".zip"]})
    assert result == {".pdf": ["A", "B"]}
