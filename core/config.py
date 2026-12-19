"""Настройки FSShelf: расположение данных, значения по умолчанию, чтение и запись."""

from __future__ import annotations

import json
import os
from pathlib import Path

APP_NAME = "FSShelf"
APP_TITLE = "FSShelf"

CATEGORY_ORDER = [
    "Документы",
    "Картинки",
    "Инсталляторы",
    "Архивы",
    "Видео",
    "Аудио",
    "Код",
    "Другое",
]

DEFAULT_CATEGORIES: dict[str, list[str]] = {
    "Документы": [
        ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
        ".txt", ".rtf", ".odt", ".ods", ".epub", ".csv", ".djvu",
    ],
    "Картинки": [
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg",
        ".heic", ".tif", ".tiff", ".ico", ".raw",
    ],
    "Инсталляторы": [".exe", ".msi", ".msix", ".appx", ".iso", ".img", ".dmg", ".apk"],
    "Архивы": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".zst"],
    "Видео": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv", ".m4v", ".ts"],
    "Аудио": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".opus", ".wma"],
    "Код": [
        ".py", ".js", ".ts", ".jsx", ".tsx", ".json", ".html", ".css",
        ".java", ".cpp", ".c", ".h", ".cs", ".go", ".rs", ".sh", ".bat",
        ".ps1", ".sql", ".yml", ".yaml",
    ],
    "Другое": [],
}

# Незавершённые загрузки: по умолчанию не сортируем и не удаляем.
TEMP_EXTENSIONS = [
    ".tmp", ".temp", ".crdownload", ".part", ".partial",
    ".download", ".!ut", ".opdownload",
]

DELETE_MODES = ("recycle", "permanent")


def app_data_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home() / ".config")
    directory = Path(base) / APP_NAME
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def settings_path() -> Path:
    return app_data_dir() / "settings.json"


def history_path() -> Path:
    return app_data_dir() / "history.jsonl"


def default_downloads() -> str:
    downloads = Path.home() / "Downloads"
    return str(downloads if downloads.exists() else Path.home())


def _normalize_ext(value: str) -> str:
    text = str(value).strip().lower()
    if not text:
        return ""
    if not text.startswith("."):
        text = "." + text
    if any(ch in text for ch in ' \\/:*?"<>|'):
        return ""
    return text


def normalize_categories(raw: dict | None) -> dict[str, list[str]]:
    """Приводит словарь категорий к виду {название: ['.ext', ...]}."""
    result: dict[str, list[str]] = {}
    if isinstance(raw, dict):
        for name, extensions in raw.items():
            title = str(name).strip()
            if not title:
                continue
            cleaned: list[str] = []
            for item in extensions or []:
                ext = _normalize_ext(item)
                if ext and ext not in cleaned:
                    cleaned.append(ext)
            result[title] = cleaned

    if not result:
        result = {name: list(exts) for name, exts in DEFAULT_CATEGORIES.items()}
    result.setdefault("Другое", [])

    ordered: dict[str, list[str]] = {}
    for name in CATEGORY_ORDER:
        if name in result:
            ordered[name] = result.pop(name)
    for name, exts in result.items():
        ordered[name] = exts
    return ordered


def default_settings() -> dict:
    return {
        "source_dir": default_downloads(),
        "delete_mode": "recycle",
        "categories": {name: list(exts) for name, exts in DEFAULT_CATEGORIES.items()},
        "skip_incomplete": True,
        "cleanup_days": 30,
        "cleanup_min_size_mb": 0,
        "cleanup_categories": ["Архивы", "Инсталляторы"],
        "window": {"w": 1180, "h": 780},
    }


def load_settings() -> dict:
    settings = default_settings()
    try:
        raw = json.loads(settings_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = {}

    if isinstance(raw, dict):
        source = raw.get("source_dir")
        if isinstance(source, str) and source.strip():
            settings["source_dir"] = source
        if raw.get("delete_mode") in DELETE_MODES:
            settings["delete_mode"] = raw["delete_mode"]
        if isinstance(raw.get("categories"), dict):
            settings["categories"] = normalize_categories(raw["categories"])
        if isinstance(raw.get("skip_incomplete"), bool):
            settings["skip_incomplete"] = raw["skip_incomplete"]
        if isinstance(raw.get("cleanup_days"), int) and raw["cleanup_days"] >= 0:
            settings["cleanup_days"] = raw["cleanup_days"]
        if isinstance(raw.get("cleanup_min_size_mb"), (int, float)) and raw["cleanup_min_size_mb"] >= 0:
            settings["cleanup_min_size_mb"] = raw["cleanup_min_size_mb"]
        if isinstance(raw.get("cleanup_categories"), list):
            settings["cleanup_categories"] = [str(x) for x in raw["cleanup_categories"]]
        window = raw.get("window")
        if isinstance(window, dict):
            width = window.get("w")
            height = window.get("h")
            if isinstance(width, int) and isinstance(height, int):
                settings["window"] = {"w": width, "h": height}

    return settings


def save_settings(settings: dict) -> None:
    path = settings_path()
    tmp = path.with_name(path.name + ".tmp")
    payload = dict(settings)
    payload["categories"] = normalize_categories(settings.get("categories"))
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)
