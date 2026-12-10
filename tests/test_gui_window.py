"""Offscreen GUI tests: scan → dry-run → apply → undo with a fake pool."""

from __future__ import annotations

import struct
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (  # noqa: F401
    QApplication,
    QCheckBox,
    QComboBox,
    QLabel,
    QPushButton,
    QTableWidget,
)

from steadycolor.app import service
from steadycolor.app.settings import GuiSettings
from steadycolor.app.window import MainWindow
from steadycolor.cli import LedgerStore
from steadycolor.pool_write import ICS_PROPERTY, PoolSession

_XML = (
    b'<?xml version="1.0"?><NonRealTimeMeta><AcquisitionRecord>'
    b'<Group name="CameraUnitMetadataSet">'
    b'<Item name="CaptureGammaEquation" value="s-log3-cine"/>'
    b'<Item name="CaptureColorPrimaries" value="s-gamut3-cine"/>'
    b"</Group></AcquisitionRecord></NonRealTimeMeta>"
)


def _box(btype: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload) + 8) + btype + payload


def _sony_mp4(path: Path) -> Path:
    meta = b"\x00\x00\x00\x00" + _box(b"hdlr", b"\x00" * 20) + _box(b"xml ", _XML)
    path.write_bytes(_box(b"ftyp", b"mp42") + _box(b"mdat", b"\x00" * 16) + _box(b"meta", meta))
    return path


@dataclass
class FakeClip:
    name: str
    properties: dict[str, str] = field(default_factory=dict)
    calls: list[str] = field(default_factory=list)
    color: str = ""
    metadata: dict[str, str] = field(default_factory=dict)
    markers: dict[int, dict[str, Any]] = field(default_factory=dict)

    def get_property(self, key: str) -> str:
        return self.properties.get(key, "")

    def set_property(self, key: str, value: str) -> bool:
        self.calls.append(f"set:{key}={value}")
        self.properties[key] = value
        return True

    def get_color(self) -> str:
        return self.color

    def set_color(self, color: str) -> bool:
        self.color = color
        return True

    def clear_color(self) -> bool:
        self.color = ""
        return True

    def get_markers(self) -> dict[int, dict[str, Any]]:
        return dict(self.markers)

    def add_marker(
        self, frame: int, color: str, name: str, note: str, duration: int, custom_data: str
    ) -> bool:
        self.markers[frame] = {"customData": custom_data}
        return True

    def delete_marker_by_custom_data(self, custom_data: str) -> bool:
        return True

    def get_metadata(self, key: str) -> str:
        return self.metadata.get(key, "")

    def set_metadata(self, key: str, value: str) -> bool:
        self.metadata[key] = value
        return True


@dataclass
class FakeProject:
    settings: dict[str, str] = field(
        default_factory=lambda: {
            "colorScienceMode": "davinciYRGBColorManagedv2",
            "isAutoColorManage": "0",
            "separateColorSpaceAndGamma": "1",
        }
    )
    log: list[tuple[str, str]] = field(default_factory=list)

    def GetName(self) -> str:
        return "2026.11.20 (Copy)"

    def GetSettings(self) -> dict[str, str]:
        return dict(self.settings)

    def GetSetting(self, key: str) -> str:
        return self.settings.get(key, "")

    def SetSetting(self, key: str, value: str) -> bool:
        self.log.append((key, value))
        self.settings[key] = value
        return True


def _store(tmp_path: Path) -> QSettings:
    return QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)


def _make_window(
    tmp_path: Path,
    *,
    apply_enabled: bool = False,
    dry_run: bool = True,
    language: str = "ru",
    donate_thanked: bool = False,
) -> tuple[MainWindow, FakeClip, FakeProject]:
    clip = FakeClip("a.mp4")
    clip.properties["File Path"] = str(_sony_mp4(tmp_path / "a.mp4"))
    project = FakeProject()
    session = PoolSession(clips={"a.mp4": clip}, project=project)
    settings = GuiSettings(
        apply_enabled=apply_enabled, dry_run=dry_run, language=language, donate_thanked=donate_thanked
    )
    window = MainWindow(
        session_factory=lambda: session,
        ledger=LedgerStore(tmp_path / "ledger"),
        settings=settings,
        settings_store=_store(tmp_path),
        run_async=False,
    )
    return window, clip, project


def _button(window: MainWindow, name: str) -> QPushButton:
    button = window.findChild(QPushButton, name)
    assert button is not None
    return button


def _check(window: MainWindow, name: str) -> QCheckBox:
    box = window.findChild(QCheckBox, name)
    assert box is not None
    return box


def _table(window: MainWindow) -> QTableWidget:
    table = window.findChild(QTableWidget, "previewTable")
    assert table is not None
    return table


def test_initial_state_is_safe(qapp: QApplication, tmp_path: Path) -> None:
    window, _clip, _project = _make_window(tmp_path)

    assert not _check(window, "masterEnable").isChecked()
    assert not _check(window, "onlyEmpty").isEnabled()
    assert not _check(window, "dryRun").isEnabled()
    assert not _button(window, "applyButton").isEnabled()
    assert _button(window, "scanButton").isEnabled()
    assert not _check(window, "family_canon").isEnabled()
    assert _check(window, "family_sony").isEnabled()
    assert _check(window, "family_dji").isEnabled()
    window.close()


def test_scan_preview_and_master_gate(qapp: QApplication, tmp_path: Path) -> None:
    window, _clip, _project = _make_window(tmp_path)

    _button(window, "scanButton").click()
    table = _table(window)
    assert table.rowCount() == 1
    assert table.item(0, 3).text() == "S-Gamut3.Cine/S-Log3"
    assert not _button(window, "applyButton").isEnabled()

    master = _check(window, "masterEnable")
    master.setChecked(True)
    assert _check(window, "onlyEmpty").isEnabled()
    assert _check(window, "dryRun").isEnabled()
    assert _button(window, "applyButton").isEnabled()
    window.close()


def test_dry_run_apply_writes_nothing(qapp: QApplication, tmp_path: Path) -> None:
    window, clip, project = _make_window(tmp_path, apply_enabled=True, dry_run=True)
    _button(window, "scanButton").click()
    _button(window, "applyButton").click()

    assert clip.calls == []
    assert ICS_PROPERTY not in clip.properties
    assert project.log == []
    assert not (tmp_path / "ledger" / "pool_write_ledger.json").exists()
    window.close()


def test_real_apply_writes_with_mode_switch_and_ledger(qapp: QApplication, tmp_path: Path) -> None:
    window, clip, project = _make_window(tmp_path, apply_enabled=True, dry_run=False)
    _button(window, "scanButton").click()
    _button(window, "applyButton").click()

    assert clip.properties[ICS_PROPERTY] == "S-Gamut3.Cine/S-Log3"
    assert project.log == [
        ("separateColorSpaceAndGamma", "0"),
        ("separateColorSpaceAndGamma", "1"),
    ]
    ledger = tmp_path / "ledger" / "pool_write_ledger.json"
    assert ledger.exists()
    # Rescan after apply: the clip now matches the detected profile.
    assert _table(window).item(0, 3).text() == "уже верно"
    assert not _button(window, "applyButton").isEnabled()
    assert _button(window, "undoButton").isEnabled()
    window.close()


def test_undo_restores_previous_value(qapp: QApplication, tmp_path: Path) -> None:
    window, clip, _project = _make_window(tmp_path, apply_enabled=True, dry_run=False)
    _button(window, "scanButton").click()
    _button(window, "applyButton").click()
    _button(window, "undoButton").click()

    assert clip.properties[ICS_PROPERTY] == ""
    assert _table(window).item(0, 3).text() == "S-Gamut3.Cine/S-Log3"
    window.close()


def test_language_switch_retranslates(qapp: QApplication, tmp_path: Path) -> None:
    window, _clip, _project = _make_window(tmp_path)
    combo = window.findChild(QComboBox, "languageCombo")
    assert combo is not None
    # default is "system" (index 0); resolve to a known state first
    codes = window._language_codes
    assert codes[0] == "system"
    combo.setCurrentIndex(codes.index("ru"))
    assert _button(window, "scanButton").text() == "Сканировать"
    combo.setCurrentIndex(codes.index("en"))  # English
    assert window._settings.language == "en"
    assert _button(window, "scanButton").text() == "Scan"
    assert _button(window, "applyButton").text() == "Apply"
    # back to Russian
    combo.setCurrentIndex(codes.index("ru"))
    assert _button(window, "scanButton").text() == "Сканировать"


def test_idle_status_reflects_write_state(qapp: QApplication, tmp_path: Path) -> None:
    """The status bar must not claim writes are off when they are enabled."""
    status = lambda window: window.findChild(QLabel, "statusText").text()  # noqa: E731

    window, _clip, _project = _make_window(tmp_path)
    assert "запись отключена" in status(window)

    window, _clip, _project = _make_window(tmp_path, apply_enabled=True, dry_run=True)
    assert "отчёт без записи" in status(window)

    window, _clip, _project = _make_window(tmp_path, apply_enabled=True, dry_run=False)
    assert "пишет ICS/IG" in status(window)


def test_about_button_opens_dialog(qapp: QApplication, tmp_path: Path) -> None:
    from steadycolor.app.about import AboutDialog

    window, _clip, _project = _make_window(tmp_path)
    button = window.findChild(QPushButton, "aboutButton")
    assert button is not None
    dialog = AboutDialog(window)
    assert "SteadyColor" in dialog.windowTitle()
    texts = " ".join(child.text() for child in dialog.findChildren(QLabel))
    assert "github.com/deadman911/resolve-color-setup" in texts
    assert "steadytakes.com" in texts
    dialog.deleteLater()


def test_tampered_bundle_blocks_writes(qapp: QApplication, tmp_path: Path, monkeypatch) -> None:
    import steadycolor.app.window as window_mod

    monkeypatch.setattr(window_mod, "integrity_status", lambda: (False, "seal mismatch"))
    window2, _clip, _project = _make_window(tmp_path, apply_enabled=True, dry_run=False)
    status = window2.findChild(QLabel, "statusText")
    assert "подпись приложения нарушена" in status.text()
    # even with a plan present the write stays blocked
    from steadycolor.plan import AutocolorRow

    window2._rows = [AutocolorRow("a.mp4", "", None, None, None, "S-Gamut3.Cine/S-Log3", None)]
    window2._update_controls()
    assert not window2._apply_button.isEnabled()


def test_donate_dialog_flow(qapp: QApplication, tmp_path: Path) -> None:
    """D21/D33-port: donation prompt on close and on Cmd+Q (Quit event),
    follows app language, suppressed after «I already supported»."""
    from steadycolor.app import i18n
    from steadycolor.app.donate import DonateDialog

    window, _clip, _project = _make_window(tmp_path, language="en")
    assert not window._settings.donate_thanked
    window.close()
    assert window._donate_asked is True
    assert window._settings.donate_thanked is False  # honor system, not yet
    # D33: the offer is a real visible top-level window after the close
    assert window._donate_dialog is not None and window._donate_dialog.isVisible()
    window._donate_dialog.close()
    # D33: Cmd+Q (Quit event, no closeEvent) is swallowed once for the
    # offer; the next Quit passes through so the app can actually exit
    from PySide6.QtCore import QEvent

    window2, _clip2, _project2 = _make_window(tmp_path, language="ru")
    assert window2.eventFilter(qapp, QEvent(QEvent.Type.Quit)) is True
    assert window2._donate_asked is True
    assert window2.eventFilter(qapp, QEvent(QEvent.Type.Quit)) is False
    assert window2._donate_dialog is not None
    window2._donate_dialog.close()
    window2.close()

    i18n.set_language("en")
    captured: list[bool] = []

    def on_already() -> None:
        captured.append(True)

    dialog = DonateDialog(on_already=on_already)
    texts = [b.text() for b in dialog.findChildren(QPushButton)]
    assert "Donate 💛" in texts
    assert "I already supported — don't show again" in texts
    assert "Close" in texts
    dialog._already()
    assert captured == [True]
    assert dialog.result() == DonateDialog.ALREADY
    dialog.close()

    i18n.set_language("ru")
    dialog_ru = DonateDialog(on_already=on_already)
    texts_ru = [b.text() for b in dialog_ru.findChildren(QPushButton)]
    assert "Отблагодарить 💛" in texts_ru
    assert "Я уже поддержал — больше не показывать" in texts_ru
    dialog_ru._already()
    dialog_ru.close()
    i18n.set_language("system")


def test_donate_suppressed_after_flag(qapp: QApplication, tmp_path: Path) -> None:
    window, _clip, _project = _make_window(tmp_path, donate_thanked=True)
    window.close()
    assert window._donate_asked is False  # flag set → prompt skipped entirely


def test_donate_url() -> None:
    from steadycolor.app.donate import DONATE_URL

    assert DONATE_URL == "https://steadytakes.payform.ru"


def test_close_with_running_worker_cancels_instead_of_aborting(
    qapp: QApplication, tmp_path: Path, monkeypatch
) -> None:
    def slow_until_cancelled(session, **kwargs):  # noqa: ANN001 - fake service signature
        event = kwargs["cancel_event"]
        while not event.is_set():
            time.sleep(0.005)
        return []

    monkeypatch.setattr(service, "scan_pool", slow_until_cancelled)
    clip = FakeClip("a.mp4")
    clip.properties["File Path"] = str(_sony_mp4(tmp_path / "a.mp4"))
    session = PoolSession(clips={"a.mp4": clip}, project=FakeProject())
    window = MainWindow(
        session_factory=lambda: session,
        ledger=LedgerStore(tmp_path / "ledger"),
        settings=GuiSettings(donate_thanked=True),
        settings_store=_store(tmp_path),
        run_async=True,
    )
    window.show()
    qapp.processEvents()
    window._on_scan()
    deadline = time.monotonic() + 5
    while (window._worker is None or not window._worker.isRunning()) and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.005)
    assert window._worker is not None and window._worker.isRunning()
    started = time.monotonic()
    window.close()  # must cancel + join the worker, not abort with a running QThread child
    assert time.monotonic() - started < 5
    qapp.processEvents()
    assert window._worker is None or not window._worker.isRunning()
