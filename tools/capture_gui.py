"""Offscreen capture of the real ColorSetup window (v0.1) with a fake pool.

Design/verification artifact: no live Resolve, no writes.  Saves
``docs/mockups/app_v0_1_<state>.png``.
"""

from __future__ import annotations

import os
import struct
import sys
import tempfile
from pathlib import Path
from typing import Any

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QSettings  # noqa: E402
from PySide6.QtWidgets import QApplication, QCheckBox, QPushButton  # noqa: E402

from colorsetup.app.settings import GuiSettings  # noqa: E402
from colorsetup.app.theme import apply_theme  # noqa: E402
from colorsetup.app.window import MainWindow  # noqa: E402
from colorsetup.cli import LedgerStore  # noqa: E402
from colorsetup.pool_write import ICS_PROPERTY, PoolSession  # noqa: E402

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


class FakeClip:
    def __init__(self, name: str, path: str = "", current: str = "") -> None:
        self.name = name
        self._props = {
            "File Path": path,
            "Video Codec": "H.265 Main 10 L5.1",
            "Resolution": "3840x2160",
            "FPS": "50.0",
            "Duration": "00:00:06:36",
            "Frames": "336",
            "Data Level": "Auto",
        }
        if current:
            self._props[ICS_PROPERTY] = current
        self.color = ""

    def get_property(self, key: str) -> str:
        return self._props.get(key, "")

    def set_property(self, key: str, value: str) -> bool:
        self._props[key] = value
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
        return {}

    def add_marker(self, *args: Any, **kwargs: Any) -> bool:
        return True

    def delete_marker_by_custom_data(self, custom_data: str) -> bool:
        return True

    def get_metadata(self, key: str) -> str:
        return ""

    def set_metadata(self, key: str, value: str) -> bool:
        return True


class FakeProject:
    def __init__(self) -> None:
        self._settings = {
            "colorScienceMode": "davinciYRGBColorManagedv2",
            "isAutoColorManage": "0",
            "separateColorSpaceAndGamma": "1",
        }

    def GetName(self) -> str:
        return "2026.11.20 (Copy)"

    def GetSettings(self) -> dict[str, str]:
        return dict(self._settings)

    def GetSetting(self, key: str) -> str:
        return self._settings.get(key, "")

    def SetSetting(self, key: str, value: str) -> bool:
        self._settings[key] = value
        return True


def _compose(window_img: Any, popup_img: Any, out: Path) -> None:
    from PySide6.QtGui import QColor, QPainter, QPixmap

    gap = 16
    width = window_img.width() + gap + popup_img.width()
    height = max(window_img.height(), popup_img.height() + 24)
    canvas = QPixmap(width, height)
    canvas.fill(QColor("#101216"))
    painter = QPainter(canvas)
    painter.drawPixmap(0, 0, window_img)
    painter.drawPixmap(window_img.width() + gap, 24, popup_img)
    painter.end()
    canvas.save(str(out))
    print(f"saved {out.relative_to(ROOT)}")


def _capture(window: Any, app: QApplication, name: str, *, scan: bool = False) -> None:
    if scan:
        master = window.findChild(QCheckBox, "masterEnable")
        master.setChecked(True)
        window.findChild(QPushButton, "scanButton").click()
        for _ in range(3):
            app.processEvents()
    out = ROOT / "docs" / "mockups" / name
    window.grab().save(str(out))
    print(f"saved {out.relative_to(ROOT)}")


def main() -> int:
    workdir = Path(tempfile.mkdtemp(prefix="colorsetup-capture-"))
    clips = {
        "A007C003_260101_R1EC.mp4": FakeClip(
            "A007C003_260101_R1EC.mp4", str(_sony_mp4(workdir / "empty.mp4"))
        ),
        "A007C004_260101_R1EC.mp4": FakeClip(
            "A007C004_260101_R1EC.mp4",
            str(_sony_mp4(workdir / "filled.mp4")),
            current="S-Gamut3.Cine/S-Log3",
        ),
        "C0001.MXF": FakeClip("C0001.MXF", str(workdir / "unknown.mxf")),
    }
    session = PoolSession(clips=clips, project=FakeProject())

    app = QApplication(sys.argv)
    apply_theme(app)
    window = MainWindow(
        session_factory=lambda: session,
        ledger=LedgerStore(workdir / "ledger"),
        settings=GuiSettings(),
        settings_store=QSettings(str(workdir / "settings.ini"), QSettings.Format.IniFormat),
        run_async=False,
    )
    for lang in ("ru", "en"):
        settings = GuiSettings(language=lang)
        window = MainWindow(
            session_factory=lambda: session,
            ledger=LedgerStore(workdir / "ledger"),
            settings=settings,
            settings_store=QSettings(str(workdir / f"settings_{lang}.ini"), QSettings.Format.IniFormat),
            run_async=False,
        )
        window.resize(1100, 680)
        window.show()
        for _ in range(3):
            app.processEvents()
        suffix = "" if lang == "ru" else f"_{lang}"
        _capture(window, app, f"app_v0_1_idle{suffix}.png")
        _capture(window, app, f"app_v0_1_scanned{suffix}.png", scan=True)

        # select the second row → the inspector popup appears next to the window
        window._table.selectRow(1)
        for _ in range(3):
            app.processEvents()
        inspector = window._inspector
        assert inspector is not None
        _compose(window.grab(), inspector.grab(), ROOT / "docs" / "mockups" / f"app_v0_1_inspector{suffix}.png")
        window.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
