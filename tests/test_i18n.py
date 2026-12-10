"""Completeness gate: EN overlay must cover every canonical user-facing string."""

from __future__ import annotations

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
