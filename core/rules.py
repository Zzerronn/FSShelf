"""Правила сопоставления файлов категориям."""

from __future__ import annotations

from pathlib import Path

from .config import TEMP_EXTENSIONS

UNSORTED = "Другое"
TEMP_CATEGORY = "Временные"


def normalize_ext(value: str) -> str:
    text = str(value).strip().lower()
    if not text:
        return ""
    if not text.startswith("."):
        text = "." + text
    if any(ch in text for ch in ' \\/:*?"<>|'):
        return ""
    return text


def split_extensions(text: str) -> list[str]:
    """Разбирает строку вида 'pdf, docx; .txt' в список расширений."""
    result: list[str] = []
    for chunk in text.replace(";", ",").replace(" ", ",").split(","):
        ext = normalize_ext(chunk)
        if ext and ext not in result:
            result.append(ext)
    return result


def extension_map(categories: dict[str, list[str]]) -> dict[str, str]:
    """Строит карту расширение -> категория. При дублях побеждает первая категория."""
    mapping: dict[str, str] = {}
    for category, extensions in categories.items():
        for raw in extensions:
            ext = normalize_ext(raw)
            if ext and ext not in mapping:
                mapping[ext] = category
    return mapping


def category_for(filename: str, mapping: dict[str, str], fallback: str = UNSORTED) -> str:
    """Определяет категорию по имени файла, учитывая составные расширения (.tar.gz)."""
    suffixes = Path(filename.lower()).suffixes
    for count in (2, 1):
        if len(suffixes) >= count:
            ext = "".join(suffixes[-count:])
            if ext in mapping:
                return mapping[ext]
    return fallback


def is_temp_file(path: Path) -> bool:
    name = path.name.lower()
    return any(name.endswith(ext) for ext in TEMP_EXTENSIONS)


def duplicates(categories: dict[str, list[str]]) -> dict[str, list[str]]:
    """Возвращает расширения, назначенные более чем одной категории."""
    seen: dict[str, list[str]] = {}
    for category, extensions in categories.items():
        for raw in extensions:
            ext = normalize_ext(raw)
            if not ext:
                continue
            seen.setdefault(ext, []).append(category)
    return {ext: cats for ext, cats in seen.items() if len(cats) > 1}
