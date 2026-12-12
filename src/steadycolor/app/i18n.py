"""Display-layer language switch (RU canonical / EN overlay).

Canonical strings in the codebase are Russian (tests and domain reports depend
on them); this module translates them at display time only.  ``t(text)``
returns the text unchanged for Russian and the overlay value for English —
unknown strings pass through, so nothing ever breaks when a phrase is missed.

Selection lives in QSettings (``options/language``), persisted by
:class:`steadycolor.app.settings.GuiSettings`.
"""

from __future__ import annotations

import re
from typing import Any

LANGUAGES: tuple[tuple[str, str], ...] = (
    ("system", "Как в системе"),
    ("ru", "Русский"),
    ("en", "English"),
)

_en: dict[str, str] = {
    # window chrome
    "SteadyColor for Resolve": "SteadyColor for Resolve",
    "Медиапул": "Media Pool",
    "Resolve не подключён": "Resolve not connected",
    "Resolve подключён": "Resolve connected",
    "ОПЦИИ": "OPTIONS",
    "Применять ICS / IG": "Apply ICS / IG",
    "Заполнять только пустые": "Fill only empty fields",
    "Выкл.: неверные исправляются по метаданным (Rec.709 → ICS камеры).": "Off: wrong values are corrected from metadata (Rec.709 → camera ICS)",
    "Без записи (только отчёт)": "Report only (no writes)",
    "ПАРАМЕТРЫ": "OPTIONS",
    "СЕМЕЙСТВА КАМЕР": "CAMERA FAMILIES",
    "ИСТОЧНИКИ ПРОФИЛЯ": "PROFILE SOURCES",
    "Производитель доступен, когда распознавание подтверждено на реальном файле.": "A vendor can be enabled only after its detection is proven on a real sample file.",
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
    "О программе": "About",
    "О программе SteadyColor": "About SteadyColor",
    "Скачать релиз": "Download release",
    "Другой проект автора": "Another project by the author",
    "Закрыть": "Close",
    "Назначение клипам медиапула Input Color Space / Input Gamma по метаданным видеофайла: Sony, Panasonic, DJI, Blackmagic RAW. Запись — только через журнал с откатом; медиафайлы не изменяются.": "Assigns Input Color Space / Input Gamma to media pool clips from video file metadata: Sony, Panasonic, DJI, Blackmagic RAW. Writes go through a ledger with undo; media files are never modified.",
    "Проверено: macOS 15+ · Apple Silicon · Resolve 19.1+ Studio (RCM v2) · PySide6 6.12": "Verified on: macOS 15+ · Apple Silicon · Resolve 19.1+ Studio (RCM v2) · PySide6 6.12",
    # table
    "Файл": "File",
    "ICS": "ICS",
    "Профиль": "Profile",
    "Действие / причина": "Action / reason",
    "(пусто)": "(empty)",
    # row states (plan.py canonical values)
    "уже заполнено": "already set",
    "уже верно": "already correct",
    "файл не найден на диске": "file not found on disk",
    "стандартный профиль (Rec.709) — не трогаем": "standard profile (Rec.709) — left alone",
    "профиль не найден в файле": "profile not found in file",
    # status fragments
    "файлов": "files",
    "к записи": "to write",
    "без изменений": "unchanged",
    "отчёт: без записи": "report: nothing written",
    " · откат не вернёт «Project» (Resolve его не пишет)": " · undo will not restore «Project» (Resolve refuses to write it)",
    "Ошибка: {message}": "Error: {message}",
    "GUARD: {report.guard_error}": "GUARD: {report.guard_error}",
    "режим не RCM v2": "not in RCM v2 mode",
    "Язык интерфейса": "Interface language",
    "Вам нравится SteadyColor?": "Enjoying SteadyColor?",
    "Если он экономит вам время при расстановке ICS/IG — вы можете поддержать разработку.\n"
    "Донаты помогают SteadyColor оставаться бесплатным и независимым.": (
        "If it saves you time assigning ICS/IG, you can support its development.\n"
        "Donations keep SteadyColor free and independent."
    ),
    "Отблагодарить 💛": "Donate 💛",
    "Я уже поддержал — больше не показывать": "I already supported — don't show again",
    "Как в системе": "System default",
    # family hints (registry)
    "готов · NRT XML": "ready · NRT XML",
    "готов · P2 XML (V-Log)": "ready · P2 XML (V-Log)",
    "готов · mp4 keys/djmd": "ready · mp4 keys/djmd",
    "BRAW · Resolve ставит сам": "BRAW · Resolve sets it itself",
    "контейнер · ISO 23001-8": "container · ISO 23001-8",
    "Теги контейнера": "Container tags",
    "готов": "ready",
    "нужен образец (T{info.tier})": "needs a sample (T{info.tier})",
    # about dialog
    # inspector panel
    "Метаданные файла": "File metadata",
    "СЪЁМКА": "CAPTURE",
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
    "Битность": "Bit depth",
    "Субдискретизация": "Chroma sampling",
    "Контейнер": "Container",
    "Битрейт (сред.)": "Avg bitrate",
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
    "Объектив": "Lens",
    "Апертура": "Aperture",
    "Дата съёмки": "Recorded",
    "Сжатие": "Compression",
    # capture values
    "10 бит": "10-bit",
    "8 бит": "8-bit",
    "12 бит": "12-bit",
    "моно": "mono",
    # idle / integrity statuses
    "Готово · запись отключена · «Сканировать» — только отчёт": "Ready · writes off · Scan = report only",
    "Готово · запись включена · «Применить» — отчёт без записи": "Ready · writes on · Apply = report without writes",
    "Готово · запись включена · «Применить» пишет ICS/IG (с журналом)": "Ready · writes on · Apply writes ICS/IG (with ledger)",
    "ВНИМАНИЕ: подпись приложения нарушена — запись заблокирована.": "WARNING: app signature is broken — writes are blocked.",
    # domain skip reasons / errors surfaced in the table and status bar
    "DJI D-Cinelike: ICS не подтверждён живой проверкой": "DJI D-Cinelike: ICS not verified on a live sample",
    "HLG/BT.2020: ICS для HLG не подтверждён живой проверкой": "HLG/BT.2020: HLG ICS not verified on a live sample",
    "HLG/BT.2020: Resolve на импорте сам ставит пару Rec.2020 (Scene) + Rec.2100 HLG; запись ICS сбросит гамму в Rec.709 — выставьте пару вручную при необходимости": "HLG/BT.2020: Resolve imports the pair Rec.2020 (Scene) + Rec.2100 HLG itself; writing ICS resets gamma to Rec.709 — set the pair manually if needed",
    "HDR PQ из colr/CICP: строка ICS не подтверждена живой проверкой — не пишем": "HDR PQ from colr/CICP: ICS string not verified on a live sample — not written",
    "Sony Cine4: кривая не S-Log, примарисы S-Gamut3.Cine — точной пары ICS в Resolve "
    "нет (S-Log3 — чужая передаточная кривая); назначьте профиль вручную при необходимости": (
        "Sony Cine4: the curve is not S-Log and the primaries are S-Gamut3.Cine — Resolve has "
        "no exact ICS pair (substituting S-Log3 is a different transfer curve); "
        "set the profile manually if needed"
    ),
    "клип не найден в медиапуле": "clip not found in media pool",
    "журнал записей пуст": "ledger is empty",
    "не удалось переключить separateColorSpaceAndGamma": "failed to switch separateColorSpaceAndGamma",
    "не удалось включить separateColorSpaceAndGamma": "failed to enable separateColorSpaceAndGamma",
    "ВНИМАНИЕ: separateColorSpaceAndGamma остался в режиме 0 — верните вручную в Project Settings.": "WARNING: separateColorSpaceAndGamma left at 0 — restore it manually in Project Settings.",
    "ВНИМАНИЕ: separateColorSpaceAndGamma остался в режиме 1 — верните вручную в Project Settings.": "WARNING: separateColorSpaceAndGamma left at 1 — restore it manually in Project Settings.",
    "Авто-запись в медиапул разрешена только для проекта DaVinci YRGB Color Managed v2 с выключенным auto color management (проверено живьём 2026-12-08).": "Writing to the media pool is allowed only for a DaVinci YRGB Color Managed v2 project with auto color management off (verified live on 2026-12-08).",
    "поиск профиля выключен (нет активных семейств)": "profile search is off (no active families)",
    "пропуск": "skip",
    "Мбит/с": "Mbit/s",
    "Доступен после подтверждения на реальном файле.": "Available after detection is proven on a real file.",
    "Журнал записей повреждён: {error}": "Ledger is corrupted: {error}",
    "запись прервана пользователем": "write cancelled by user",
    "откат прерван пользователем": "undo cancelled by user",
    "сканирование прервано пользователем": "scan cancelled by user",
    # bridge errors (shown through the status bar)
    "Не найден модуль DaVinciResolveScript. Установите DaVinci Resolve Studio или задайте RESOLVE_SCRIPT_API / RESOLVE_SCRIPT_LIB.": "DaVinciResolveScript module not found. Install DaVinci Resolve Studio or set RESOLVE_SCRIPT_API / RESOLVE_SCRIPT_LIB.",
    "Не удалось подключиться к DaVinci Resolve. Запустите Resolve и повторите.": "Could not connect to DaVinci Resolve. Start Resolve and retry.",
    "DaVinci Resolve не запущен (или внешний scripting недоступен). Запустите Resolve и повторите.": "DaVinci Resolve is not running (or external scripting is unavailable). Start Resolve and retry.",
    "DaVinci Resolve Free: внешний scripting доступен только в Studio.": "DaVinci Resolve Free: external scripting is available in Studio only.",
    "В Resolve нет открытого проекта. Откройте проект и повторите.": "No project is open in Resolve. Open a project and retry.",
    # compat warnings (status-bar tooltip)
    "PySide6 не установлен: GUI-зависимость недоступна": "PySide6 is not installed: GUI dependency unavailable",
}


# Domain strings composed at runtime: translate the fixed head, keep the
# dynamic tail (vendor names, op names, counts).
_RULES: tuple[tuple[re.Pattern[str], Any], ...] = (
    (
        re.compile(r"^(.+): клип не найден в медиапуле$"),
        lambda m: f"{m.group(1)}: clip not found in media pool",
    ),
    (
        re.compile(r"^(.+): откат ICS не выполнен — переключение режима не удалось$"),
        lambda m: f"{m.group(1)}: ICS undo failed — mode switch failed",
    ),
    (
        re.compile(r"^(.+): откат ICS не выполнен — запись не удалась$"),
        lambda m: f"{m.group(1)}: ICS undo failed — the write failed",
    ),
    (
        re.compile(
            r"^(.+): исходное значение «Project» вернуть нельзя — Resolve не принимает запись «Project» "
            r"\(проверено \d{4}-\d{2}-\d{2}\); верните вручную: клип должен снова наследовать настройки проекта$"
        ),
        lambda m: (
            f"{m.group(1)}: the original value «Project» cannot be restored — "
            "Resolve rejects writing «Project»; restore it manually: the clip must inherit project settings again"
        ),
    ),
    (
        re.compile(r"^(.+): удалённый маркер не восстанавливается$"),
        lambda m: f"{m.group(1)}: deleted marker cannot be restored",
    ),
    (
        re.compile(r"^(.+): неизвестная операция отката (.+)$"),
        lambda m: f"{m.group(1)}: unknown undo operation {m.group(2)}",
    ),
    (
        re.compile(r"^неизвестная операция: (.+)$"),
        lambda m: f"unknown operation: {m.group(1)}",
    ),
    (
        re.compile(r"^Python (.+): нужен (\d+)\.(\d+)\+, младше (\d+)\.(\d+)$"),
        lambda m: (
            f"Python {m.group(1)}: requires {m.group(2)}.{m.group(3)}+, older than {m.group(4)}.{m.group(5)}"
        ),
    ),
    (
        re.compile(r"^macOS (.+): PySide6/Qt 6\.12 требует macOS (\d+)\.(\d+)\+$"),
        lambda m: f"macOS {m.group(1)}: PySide6/Qt 6.12 requires macOS {m.group(2)}.{m.group(3)}+",
    ),
    (
        re.compile(r"^PySide6 (.+): проверена линия (\d+)\.(\d+)\.x$"),
        lambda m: f"PySide6 {m.group(1)}: tested line is {m.group(2)}.{m.group(3)}.x",
    ),
    (
        re.compile(
            r"^DaVinci Resolve (.+): нужен (\d+)\.(\d+)\+ \(Scripting API и separateColorSpaceAndGamma\)$"
        ),
        lambda m: (
            f"DaVinci Resolve {m.group(1)}: requires {m.group(2)}.{m.group(3)}+ "
            "(Scripting API and separateColorSpaceAndGamma)"
        ),
    ),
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
    (
        re.compile(r"^неизвестная пара gamma=(.+) primaries=(.+)$"),
        lambda m: f"unknown pair gamma={m.group(1)}, primaries={m.group(2)}",
    ),
    (
        re.compile(r"^неполный профиль: (.+)$"),
        lambda m: f"incomplete profile: {m.group(1)}",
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


_mode = "system"
_lang = "ru"


def _system_language() -> str:
    """Resolve OS UI language to a supported app language.

    ru locale -> Russian; anything else (including unknown/C/POSIX) -> English.
    """
    try:
        from PySide6.QtCore import QLocale

        locales = [str(x) for x in QLocale.system().uiLanguages()]
        name = str(QLocale.system().name() or "")
        for loc in locales + [name]:
            low = loc.lower().replace("_", "-").strip()
            if not low or low in {"c", "posix"}:
                continue
            if low.startswith("ru"):
                return "ru"
            return "en"
    except Exception:
        pass
    return "en"


def resolve_language(mode: str) -> str:
    if mode == "en":
        return "en"
    if mode == "ru":
        return "ru"
    return _system_language()


def set_language(lang: str) -> None:
    """Set active language mode: 'system', 'ru', or 'en'."""
    global _mode, _lang
    _mode = lang if lang in {"system", "ru", "en"} else "system"
    _lang = resolve_language(_mode)


def language() -> str:
    """Active mode ('system'/'ru'/'en')."""
    return _mode


def effective_language() -> str:
    """Resolved language actually used for strings ('ru' or 'en')."""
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
