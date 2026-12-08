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

LANGUAGES: tuple[tuple[str, str], ...] = (("ru", "Русский"), ("en", "English"))

_en: dict[str, str] = {
    # window chrome
    "ColorSetup for Resolve": "ColorSetup for Resolve",
    "Медиапул": "Media pool",
    "Resolve не подключён": "Resolve not connected",
    "Resolve подключён": "Resolve connected",
    "ПАРАМЕТРЫ": "OPTIONS",
    "Применять ICS / IG": "Apply ICS / IG",
    "Заполнять только пустые": "Fill only empty fields",
    "Если выключено: неверные значения исправляются по метаданным файла (Rec.709 → ICS камеры).": "Unchecked: wrong values are also corrected from file metadata"
    " (Rec.709 → camera ICS).",
    "Без записи (только отчёт)": "Report only (no writes)",
    "ПРОИЗВОДИТЕЛИ КАМЕР": "CAMERA VENDORS",
    "Производитель доступен, когда распознавание подтверждено на реальном файле.": "A vendor can be enabled only after its detection is"
    " proven on a real sample file.",
    "ВИДЕОФАЙЛЫ": "VIDEO FILES",
    "Нажмите «Сканировать» — здесь появится список видеофайлов:\n"
    "файл · текущий ICS · определено из файла · действие или причина": "Press Scan — the list of video files appears here:\n"
    "file · current ICS · detected from file · action or reason",
    "Сканировать": "Scan",
    "Применить": "Apply",
    "Откатить": "Undo",
    "Сканирование видеофайлов…": "Scanning video files…",
    "Запись в медиапул…": "Writing to media pool…",
    "Формирование отчёта…": "Preparing report…",
    "Откат по журналу…": "Undoing from ledger…",
    "Журнал записей пуст — откатывать нечего": "Ledger is empty — nothing to undo",
    "Готово · запись отключена — приложение ничего не меняет в проекте; "
    "«Сканировать» показывает только отчёт": "Ready · writes are off — the app changes nothing in the project; "
    "Scan produces a report only",
    # table
    "Файл": "File",
    "Текущий ICS": "Current ICS",
    "Определено из файла": "Detected from file",
    "Действие / Причина": "Action / Reason",
    "(пусто)": "(empty)",
    # row states (plan.py canonical values)
    "уже заполнено": "already set",
    "уже верно": "already correct",
    "файл не найден на диске": "file not found on disk",
    "стандартный профиль (Rec.709) — не трогаем": "standard profile (Rec.709) — left alone",
    # status fragments
    "файлов": "files",
    "к записи": "to write",
    "без изменений": "unchanged",
    "отчёт: без записи": "report: nothing written",
    " · откат не вернёт «Project» (Resolve его не пишет)": " · undo will not restore «Project»"
    " (Resolve refuses to write it)",
    "Ошибка: {message}": "Error: {message}",
    "GUARD: {report.guard_error}": "GUARD: {report.guard_error}",
    "режим не RCM v2": "not RCM v2 mode",
    # family hints (registry)
    "готов · NRT XML": "ready · NRT XML",
    "готов · P2 XML (V-Log)": "ready · P2 XML (V-Log)",
    "готов · mp4 keys/djmd": "ready · mp4 keys/djmd",
    "BRAW · Resolve ставит сам": "BRAW · Resolve sets it itself",
    "готов": "ready",
    "нужен живой образец (T{info.tier})": "needs a live sample (T{info.tier})",
    "Язык интерфейса": "Interface language",
    "поиск профиля выключен (нет активных семейств)": "profile search disabled (no active families)",
}

# Domain skip reasons composed at runtime: translate the fixed head, keep the
# vendor-name tail as is.
_PROFILE_DETECT_RE = re.compile(r"^профиль не обнаружен (\(активные семейства: .*\))$")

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
    m = _PROFILE_DETECT_RE.match(text)
    if m:
        return f"profile not detected {m.group(1)}"
    return text
