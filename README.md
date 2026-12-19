<p align="center">
  <img src="assets/icon.png" alt="Logo" width="300" />
</p>

# FSShelf — File Sort Shelf

A desktop application for Windows that brings order to your Downloads folder by organizing files into categories and removing outdated clutter.

## Features

- **One-click sorting.** Files in the selected folder are organized into subfolders: `Documents`, `Images`, `Installers`, `Archives`, `Videos`, `Audio`, `Code`, and `Other`.
- **"Refresh" button (F5).** Re-scans the folder, updates the sorting preview, and re-applies any active filters.
- **Preview.** Before any files are moved, you can view a table showing "file → category → destination," along with the total count and combined file size.
- **Flexible rules.** You can customize the "file extension → category" mappings in the "Settings" tab and even add your own categories.
- **Filter-based deletion.** Remove files based on criteria such as age (older than N days), file type, minimum size, or incomplete downloads. A checklist with the total size is displayed before any items are deleted.
- **Two deletion modes.** Choose between moving files to the Recycle Bin (recoverable) or permanent deletion (requires double confirmation).
- **Undo sorting.** Every operation is logged; the "Undo last action" button allows you to return files to their original locations.

## Safety

- Files are never overwritten; if a name conflict occurs, a suffix like ` (1)` or ` (2)` is added.
- Hidden files, system files, files currently in use, and incomplete downloads are skipped, with details provided in an on-screen report.
- Only files within the selected folder are affected; existing subfolders and symbolic links remain untouched. - Operation log: `%APPDATA%\FSShelf\history.jsonl`, settings: `%APPDATA%\FSShelf\settings.json`.

## Running the application

Requires Python 3.10+ (tested on 3.14) and PySide6.

```bash
pip install pyside6
```

`run.bat` launches the application without a console window, while `run-debug.bat` includes a console window and pauses if an error occurs.


# FSShelf — File Sort Shelf

Настольная программа для Windows, которая наводит порядок в папке загрузок: раскладывает файлы по категориям и удаляет устаревший мусор.

## Возможности

- **Сортировка по кнопке.** Файлы из выбранной папки раскладываются по подпапкам: `Документы`, `Картинки`, `Инсталляторы`, `Архивы`, `Видео`, `Аудио`, `Код`, `Другое`.
- **Кнопка «Обновить» (F5).** Перечитывает список файлов из папки: обновляет предпросмотр сортировки и, если поиск по фильтрам уже выполнялся, повторяет его.
- **Предпросмотр.** До перемещения видно таблицу «файл → категория → куда», количество и суммарный объём.
- **Гибкие правила.** Соответствие «расширение → категория» редактируется во вкладке «Настройки», можно добавлять свои категории.
- **Удаление по фильтрам.** Старше N дней, определённые типы файлов, минимальный размер, незавершённые загрузки. Перед удалением показывается список с галочками и общий объём.
- **Два режима удаления.** Корзина (по умолчанию, файлы можно восстановить) или безвозвратное удаление с двойным подтверждением.
- **Откат сортировки.** Каждая операция пишется в журнал, кнопка «Отменить последнюю» возвращает файлы на исходные места.

## Безопасность

- Файлы никогда не перезаписываются: при совпадении имён добавляется суффикс ` (1)`, ` (2)`.
- Скрытые, системные, занятые и незавершённые файлы пропускаются, отчёт выводится в окне.
- Удаляются только файлы внутри выбранной папки; папки и символические ссылки не трогаются.
- Журнал операций: `%APPDATA%\FSShelf\history.jsonl`, настройки: `%APPDATA%\FSShelf\settings.json`.

## Запуск

Требуется Python 3.10+ (проверено на 3.14) и PySide6.

```bash
pip install pyside6
```

`run.bat` запускает приложение без консоли, `run-debug.bat` — с консолью и паузой при ошибке.
