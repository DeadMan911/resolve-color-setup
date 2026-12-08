"""GuiSettings: defaults, QSettings round-trip, READY-only gating."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSettings

from colorsetup.app.settings import GuiSettings


def _store(tmp_path: Path) -> QSettings:
    return QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)


def test_defaults_are_safe() -> None:
    settings = GuiSettings()
    assert settings.apply_enabled is False  # never write without opt-in
    assert settings.only_empty is True
    assert settings.dry_run is True
    # Sony is the only READY family on 2026-12-08
    assert settings.enabled_families() == frozenset({"sony"})


def test_needs_sample_family_cannot_be_enabled() -> None:
    settings = GuiSettings(families={"dji": True, "sony": True})
    assert settings.families["dji"] is False
    assert settings.enabled_families() == frozenset({"sony"})


def test_round_trip(tmp_path: Path) -> None:
    store = _store(tmp_path)
    GuiSettings(
        apply_enabled=True,
        only_empty=False,
        dry_run=False,
        families={"sony": False, "bmd": True},
    ).save(store)

    loaded = GuiSettings.load(store)
    assert loaded.apply_enabled is True
    assert loaded.only_empty is False
    assert loaded.dry_run is False
    assert loaded.families["sony"] is False
    assert loaded.families["bmd"] is False  # NEEDS_SAMPLE stays off
    assert loaded.enabled_families() == frozenset()
