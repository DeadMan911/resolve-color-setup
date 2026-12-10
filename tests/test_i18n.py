"""Completeness gate: EN overlay must cover every canonical user-facing string."""

from __future__ import annotations

import re

import pytest

from steadycolor.app import i18n
from steadycolor.mapping import SKIP_REASONS


@pytest.fixture()
def en():
    i18n.set_language("en")
    yield
    i18n.set_language("ru")


def test_skip_reasons_are_translated(en) -> None:
    for reason in SKIP_REASONS.values():
        assert i18n.t(reason) != reason, f"missing EN: {reason}"


def test_idle_statuses_are_translated(en) -> None:
    for text in (
        "Готово · запись отключена · «Сканировать» — только отчёт",
        "Готово · запись включена · «Применить» — отчёт без записи",
        "Готово · запись включена · «Применить» пишет ICS/IG (с журналом)",
        "ВНИМАНИЕ: подпись приложения нарушена — запись заблокирована.",
        "отчёт: без записи",
        "файл не найден на диске",
    ):
        assert i18n.t(text) != text, f"missing EN: {text}"


def test_fallback_passes_through() -> None:
    i18n.set_language("en")
    assert i18n.t("что-то новое без перевода") == "что-то новое без перевода"
    i18n.set_language("ru")


def test_system_language_resolves(monkeypatch) -> None:
    from PySide6.QtCore import QLocale

    monkeypatch.setattr(QLocale, "system", staticmethod(lambda: QLocale("ru_RU")))
    i18n.set_language("system")
    assert i18n.language() == "system"
    assert i18n.effective_language() == "ru"
    assert i18n.t("Сканировать") == "Сканировать"

    monkeypatch.setattr(QLocale, "system", staticmethod(lambda: QLocale("en_US")))
    i18n.set_language("system")
    assert i18n.language() == "system"
    assert i18n.effective_language() == "en"
    assert i18n.t("Сканировать") == "Scan"
    i18n.set_language("ru")


def test_system_language_unknown_falls_back_to_english(monkeypatch) -> None:
    from PySide6.QtCore import QLocale

    monkeypatch.setattr(QLocale, "system", staticmethod(lambda: QLocale("C")))
    i18n.set_language("system")
    assert i18n.effective_language() == "en"
    assert i18n.t("Сканировать") == "Scan"
    i18n.set_language("ru")


def test_gate_domain_strings_are_translated(en) -> None:
    from steadycolor.compat import check_environment
    from steadycolor.pool_write import POOL_WRITE_GUARD_ERROR

    cyrillic = re.compile(r"[А-Яа-яЁё]")
    texts = (
        POOL_WRITE_GUARD_ERROR,
        "ВНИМАНИЕ: separateColorSpaceAndGamma остался в режиме 1 — верните вручную в Project Settings.",
        "поиск профиля выключен (нет активных семейств)",
        "Мбит/с",
        "a.mp4: клип не найден в медиапуле",
        "a.mp4: откат ICS не выполнен — переключение режима не удалось",
        "неизвестная пара gamma=x-log primaries=x-gamut",
        "неизвестная операция: OpWeird()",
        "записано: ops=1/2, ошибок=1",
        "Не найден модуль DaVinciResolveScript. Установите DaVinci Resolve "
        "Studio или задайте RESOLVE_SCRIPT_API / RESOLVE_SCRIPT_LIB.",
        "Не удалось подключиться к DaVinci Resolve. Запустите Resolve и повторите.",
        "DaVinci Resolve не запущен (или внешний scripting недоступен). Запустите Resolve и повторите.",
        "DaVinci Resolve Free: внешний scripting доступен только в Studio.",
        "В Resolve нет открытого проекта. Откройте проект и повторите.",
    )
    for text in texts:
        translated = i18n.t(text)
        assert translated != text, text
        assert not cyrillic.search(translated), (text, translated)
    warnings = check_environment(
        python_version="3.9", macos_version="14.0", pyside6_version="6.5.0", resolve_version="18.0"
    )
    assert warnings
    for warning in warnings:
        assert not cyrillic.search(i18n.t(warning)), warning
