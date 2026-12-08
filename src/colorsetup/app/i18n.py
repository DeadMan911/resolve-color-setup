"""Display-layer language switch (RU canonical / EN overlay).

Canonical strings in the codebase are Russian (tests and domain reports depend
on them); this module translates them at display time only.  ``t(text)``
returns the text unchanged for Russian and the overlay value for English —
unknown strings pass through, so nothing ever breaks when a phrase is missed.

Selection lives in QSettings (``options/language``), persisted by
:class:`colorsetup.app.settings.GuiSettings`.
"""

from __future__ import annotations

import re
from typing import Any

LANGUAGES: tuple[tuple[str, str], ...] = (("ru", "Русский"), ("en", "English"))

_en: dict[str, str] = {
    # window chrome
    "ColorSetup for Resolve": "ColorSetup for Resolve",
    "Медиапул": "Media Pool",
    "Resolve не подключён": "Resolve not connected",
    "Resolve подключён": "Resolve connected",
    "ПАРАМЕТРЫ": "OPTIONS",
    "ИСТОЧНИКИ ПРОФИЛЯ": "PROFILE SOURCES",
    "Применять ICS / IG": "Apply ICS / IG",
    "Заполнять только пустые": "Fill only empty fields",
    "Выкл.: неверные исправляются по метаданным (Rec.709 → ICS камеры).": "Off: wrong values are corrected from metadata (Rec.709 → camera ICS)",
    "Без записи (только отчёт)": "Report only (no writes)",
    "ПРОИЗВОДИТЕЛИ КАМЕР": "CAMERA VENDORS",
    "Доступен после подтверждения на реальном файле.": "Enabled after verification on a real file",
    "ВИДЕОФАЙЛЫ": "VIDEO FILES",
    "Нажмите «Сканировать»\nфайл · ICS · профиль · действие / причина": "Press Scan\nfile · ICS · profile · action / reason",
    "Сканировать": "Scan",
    "Применить": "Apply",
    "Откатить": "Undo",
    "Сканирование…": "Scanning…",
    "Запись…": "Writing…",
    "Отчёт…": "Report…",
    "Откат по журналу…": "Undoing from ledger…",
    "Журнал пуст — откатывать нечего": "Ledger empty — nothing to undo",
    "Готово · запись отключена · «Сканировать» — только отчёт": "Ready · writes off · Scan = report only",
    # table
    "Файл": "File",
    "Профиль": "Profile",
    "Действие / причина": "Action / reason",
    "(пусто)": "(empty)",
    # row states (plan.py canonical values)
    "уже заполнено": "already set",
    "уже верно": "already correct",
    "файл не найден на диске": "file not found on disk",
    "стандартный профиль (Rec.709) — не трогаем": "standard profile (Rec.709) — left alone",
    # status fragments
    "к записи": "to write",
    "без изменений": "unchanged",
    "отчёт: без записи": "report: nothing written",
    " · откат не вернёт «Project» (Resolve его не пишет)": " · undo will not restore «Project»"
    " (Resolve refuses to write it)",
    "Ошибка: {message}": "Error: {message}",
    "GUARD: {report.guard_error}": "GUARD: {report.guard_error}",
    "режим не RCM v2": "not in RCM v2 mode",
    # family hints (registry)
    "готов · NRT XML": "ready · NRT XML",
    "готов · P2 XML (V-Log)": "ready · P2 XML (V-Log)",
    "готов · mp4 keys/djmd": "ready · mp4 keys/djmd",
    "BRAW · Resolve ставит сам": "BRAW · Resolve sets it itself",
    "контейнер · ISO 23001-8": "container · ISO 23001-8",
    "Универсальные теги файла": "Generic file tags",
    "готов": "ready",
    "нужен образец (T{info.tier})": "needs a sample (T{info.tier})",
    "О программе": "About",
    "О программе ColorSetup": "About ColorSetup",
    "Скачать релиз": "Download release",
    "Другой проект автора": "Another project by the author",
    "Закрыть": "Close",
    "Назначение клипам медиапула Input Color Space / Input Gamma "
    "по метаданным видеофайла: Sony, Panasonic, DJI, Blackmagic RAW. "
    "Запись — только через журнал с откатом; медиафайлы не изменяются.": "Assigns Input Color Space / Input Gamma to media pool clips from video"
    " file metadata: Sony, Panasonic, DJI, Blackmagic RAW. Writes go through"
    " a ledger with undo; media files are never modified.",
    "Проверено: macOS 15+ · Apple Silicon · Resolve 19.1+ Studio (RCM v2) · PySide6 6.12": "Verified on: macOS 15+ · Apple Silicon · Resolve 19.1+ Studio (RCM v2) · PySide6 6.12",
    "ВНИМАНИЕ: подпись приложения нарушена — запись заблокирована. Переустановите .app.": "WARNING: app signature is broken — writes are blocked. Reinstall the .app.",
    # inspector panel
    "Метаданные файла": "File metadata",
    "СЪЁМКА": "CAPTURE",
    "Битность": "Bit depth",
    "Субдискретизация": "Chroma sampling",
    "Битрейт (сред.)": "Avg bitrate",
    "Контейнер": "Container",
    "Мбит/с": "Mbps",
    "10 бит": "10-bit",
    "8 бит": "8-bit",
    "12 бит": "12-bit",
    "моно": "mono",
    "Сжатие": "Compression",
    "Объектив": "Lens",
    "Апертура": "Aperture",
    "Дата съёмки": "Recorded",
    "ФАЙЛ": "FILE",
    "ФОРМАТ": "FORMAT",
    "КАМЕРА": "CAMERA",
    "ЦВЕТ": "COLOUR",
    "Путь": "Path",
    "Размер": "Size",
    "Изменён": "Modified",
    "Кодек": "Codec",
    "Разрешение": "Resolution",
    "Длительность": "Duration",
    "Кадров": "Frames",
    "Производитель": "Manufacturer",
    "Модель": "Model",
    "Прошивка": "Firmware",
    "Серийный №": "Serial no.",
    "Текущий ICS": "Current ICS",
    "Определено из файла": "Detected from file",
    "Пропуск": "Skip reason",
    "Действие": "Action",
    "записать": "write",
    "(не задан)": "(not set)",
    "производитель не определён": "vendor not detected",
    "Копировать всё": "Copy all",
    # domain skip reasons / errors surfaced in the table and status bar
    "DJI D-Cinelike: ICS не подтверждён живой проверкой": "DJI D-Cinelike: ICS not verified on a live sample",
    "HLG/BT.2020: ICS для HLG не подтверждён живой проверкой": "HLG/BT.2020: HLG ICS not verified on a live sample",
    "клип не найден в медиапуле": "clip not found in media pool",
    "журнал записей пуст": "ledger is empty",
    "не удалось переключить separateColorSpaceAndGamma": "failed to switch separateColorSpaceAndGamma",
    "не удалось включить separateColorSpaceAndGamma": "failed to enable separateColorSpaceAndGamma",
    "ВНИМАНИЕ: separateColorSpaceAndGamma остался в режиме 0 — верните вручную в Project Settings.": "WARNING: separateColorSpaceAndGamma left at 0 — restore it manually in Project Settings.",
    "поиск профиля выключен (нет активных семейств)": "profile search disabled (no active families)",
}

# Domain strings composed at runtime: translate the fixed head, keep the
# dynamic tail (vendor names, op names, counts).
_RULES: tuple[tuple[re.Pattern[str], Any], ...] = (
    (
        re.compile(r"^BRAW: Resolve сам применяет «(.+)» из метаданных — запись ICS не нужна$"),
        lambda m: f"BRAW: Resolve applies «{m.group(1)}» from metadata itself — no ICS write needed",
    ),
    (
        re.compile(
            r"^ICS уже нормализован Resolve в «(.+)», но Input Gamma = (.+) — "
            r"гамма отдельно через API не пишется; выставьте пару вручную в UI$"
        ),
        lambda m: (
            f"ICS normalized by Resolve to «{m.group(1)}», but Input Gamma = {m.group(2)} — "
            "gamma cannot be written standalone; set the pair manually in the UI"
        ),
    ),
    (
        re.compile(r"^профиль не найден \(семейства: (.+)?\)$"),
        lambda m: f"profile not found (families: {m.group(1) or ''})",
    ),
    (
        re.compile(r"^записано: ops=(\d+/\d+), ошибок=(\d+)$"),
        lambda m: f"written: ops={m.group(1)}, errors={m.group(2)}",
    ),
    (
        re.compile(r"^dry-run: ops=(\d+/\d+), ошибок=(\d+)$"),
        lambda m: f"dry-run: ops={m.group(1)}, errors={m.group(2)}",
    ),
    (
        re.compile(r"^(.+): Resolve отклонил операцию (.+)$"),
        lambda m: f"{m.group(1)}: Resolve rejected {m.group(2)}",
    ),
    (
        re.compile(r"^(.+): Resolve отклонил гибридную запись ICS (.+)$"),
        lambda m: f"{m.group(1)}: Resolve rejected hybrid ICS write {m.group(2)}",
    ),
    (
        re.compile(r"^(.+): клип недоступен для отката$"),
        lambda m: f"{m.group(1)}: clip unavailable for undo",
    ),
    (
        re.compile(r"^(.+): исходное значение «Project» вернуть нельзя — (.+)$"),
        lambda m: f"{m.group(1)}: the original value «Project» cannot be restored — {m.group(2)}",
    ),
    (
        re.compile(r"^(.+): откат ICS не выполнен — (.+)$"),
        lambda m: f"{m.group(1)}: ICS undo failed — {m.group(2)}",
    ),
    (
        re.compile(r"^(.+): откат ICS в пустое значение не подтверждён API$"),
        lambda m: f"{m.group(1)}: undo to an empty value is not confirmed by the API",
    ),
)


def files_word(n: int) -> str:
    """Localised noun for the scan summary: RU plural forms / EN singular-plural."""
    if _lang == "en":
        return "file" if n == 1 else "files"
    n10, n100 = n % 10, n % 100
    if n10 == 1 and n100 != 11:
        return "файл"
    if 2 <= n10 <= 4 and not 12 <= n100 <= 14:
        return "файла"
    return "файлов"


_lang = "ru"


def set_language(lang: str) -> None:
    global _lang
    _lang = "en" if lang == "en" else "ru"


def language() -> str:
    return _lang


def t(text: str) -> str:
    """Translate a canonical (Russian) display string for the active language."""
    if _lang == "ru":
        return text
    known = _en.get(text)
    if known is not None:
        return known
    for pattern, render in _RULES:
        m = pattern.match(text)
        if m:
            return render(m)
    return text
