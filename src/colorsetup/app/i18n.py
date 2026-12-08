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
    "ОПЦИИ": "OPTIONS",
    "Применять ICS / IG": "Apply ICS / IG",
    "Только пустые поля": "Only empty fields",
    "Без галочки: неверные значения исправляются по метаданным (Rec.709 → ICS камеры).": "Unchecked: wrong values are corrected from file metadata"
    " (Rec.709 → camera ICS).",
    "Dry-run отчёт (только превью)": "Dry-run report (preview only)",
    "СЕМЕЙСТВА КАМЕР": "CAMERA FAMILIES",
    "Семейство можно включить, только когда его детектор подтверждён живым образцом.": "A family can be enabled only when its detector"
    " is proven on a live sample.",
    "ПРЕВЬЮ МЕДИАПУЛА": "MEDIA POOL PREVIEW",
    "Отсканируйте медиапул — здесь появится превью:\n"
    "клип · текущий ICS · детект · план или причина skip": "Scan the media pool — the preview appears here:\n"
    "clip · current ICS · detection · plan or skip reason",
    "Сканировать": "Scan",
    "Применить": "Apply",
    "Откатить": "Undo",
    "Сканирование медиапула…": "Scanning media pool…",
    "Применение…": "Applying…",
    "Dry-run отчёт…": "Dry-run report…",
    "Откат по журналу…": "Undoing from ledger…",
    "Журнал записей пуст — откатывать нечего": "Ledger is empty — nothing to undo",
    "Готово · мастер-галочка выключена: запись ICS/IG не выполняется "
    "· «Сканировать» даёт только dry-run превью": "Ready · master switch is off: no ICS/IG writes "
    "· Scan produces a dry-run preview only",
    # table
    "Клип": "Clip",
    "Текущий ICS": "Current ICS",
    "Гамма · Гамут": "Gamma · Gamut",
    "План / Причина": "Plan / Reason",
    "(пусто)": "(empty)",
    # row states (plan.py canonical values)
    "уже выставлено": "already set",
    "уже верно": "already correct",
    "нет пути к файлу": "no file path",
    "стандартный профиль (Rec.709) — не трогаем": "standard profile (Rec.709) — left alone",
    # status fragments
    "клипов": "clips",
    "к записи": "to write",
    "без изменений": "unchanged",
    "dry-run: записи не было": "dry-run: nothing was written",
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
