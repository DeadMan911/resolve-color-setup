"""Offscreen capture of the real SteadyColor window (v0.1) with a fake pool.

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

from steadycolor.app.inspector import PANEL_GAP  # noqa: E402
from steadycolor.app.settings import GuiSettings  # noqa: E402
from steadycolor.app.theme import apply_theme  # noqa: E402
from steadycolor.app.window import MainWindow  # noqa: E402
from steadycolor.cli import LedgerStore  # noqa: E402
from steadycolor.pool_write import ICS_PROPERTY, PoolSession  # noqa: E402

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


def _qt_meta(names: list[str], values: list[str]) -> bytes:
    key_entries = b"".join(struct.pack(">I", 8 + len(n)) + b"mdta" + n.encode() for n in names)
    keys = _box(b"keys", b"\x00" * 4 + struct.pack(">I", len(names)) + key_entries)
    items = []
    for index, value in enumerate(values, start=1):
        data = _box(b"data", struct.pack(">II", 1, 0) + value.encode())
        items.append(struct.pack(">I", len(data) + 8) + struct.pack(">I", index) + data)
    ilst = _box(b"ilst", b"".join(items))
    return _box(b"meta", _box(b"hdlr", b"\x00" * 8 + b"mdta" + b"\x00" * 12) + keys + ilst)


def _dji_keys_mp4(path: Path) -> Path:
    names = [
        "com.dji.camera.CameraModel",
        "com.dji.camera.LensType",
        "com.dji.camera.ColorGammaSxS",
        "com.dji.camera.WhiteBalanceKelvin",
        "com.dji.camera.WhiteBalanceTintCc",
    ]
    values = ["PP-041", "20mm F2", "D-Log", "6180", "24"]
    # video track: hvc1 + HEVC config (chroma 4:2:0, 10 bits) so the inspector
    # can show bit depth / chroma / bitrate from this synthetic file.
    hvc_body = (
        bytes([0x01, 0x22])
        + b"\x20\x00\x00\x00"
        + b"\x00" * 6
        + bytes([0x96])
        + b"\xf0\x00"
        + b"\xfc"
        + bytes([0xFD, 0xFA, 0xFA])
        + b"\x00\x00"
        + b"\x0f\x03"
    )
    hvc1 = _box(b"hvc1", b"\x00" * 78 + _box(b"hvcC", hvc_body))
    stsd = _box(b"stsd", b"\x00" * 4 + struct.pack(">I", 1) + hvc1)
    stbl = _box(b"stbl", stsd)
    hdlr = _box(b"hdlr", b"\x00" * 8 + b"vide" + b"\x00" * 12)
    trak = _box(b"trak", _box(b"mdia", hdlr + _box(b"minf", stbl)))
    udta = _box(b"udta", _qt_meta(names, values))
    moov = _box(b"moov", trak + udta)
    path.write_bytes(_box(b"ftyp", b"isom") + _box(b"mdat", b"\x00" * (20 * 1024 * 1024)) + moov)
    return path


def _gh7_p2_mp4(path: Path) -> Path:
    xml = (
        b'<?xml version="1.0" encoding="UTF-8" standalone="no" ?>'
        b'<ClipMain xmlns="urn:schemas-Professional-Plug-in:Semi-Pro:ClipMetadata:v1.0">'
        b'<AcquisitionMetadata xmlns="urn:schemas-Professional-Plug-in:P2:CameraMetadata:v1.2">'
        b"<CameraUnitMetadata><Gamma><CaptureGamma>V-Log</CaptureGamma></Gamma>"
        b"<Gamut><CaptureGamut>V-Gamut</CaptureGamut></Gamut></CameraUnitMetadata>"
        b"</AcquisitionMetadata>"
        b"<CreationDate>2025-03-11T10:18:29+08:00</CreationDate>"
        b"<ISOSensitivity>1250</ISOSensitivity></ClipMain>"
    )
    meta = _box(b"meta", b"\x00" * 4 + _box(b"xml ", xml))
    path.write_bytes(_box(b"ftyp", b"mp42") + _box(b"mdat", b"\x00" * 16) + meta)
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


def _compose(window: Any, popup: Any, out: Path) -> None:
    """Window + inspector composite from the *actual* grabs.

    Vertical offset is the real row anchoring (the panel is positioned
    automatically on ``selectRow``): popup top vs window frame top,
    already clamped into the window's range by ``compute_position``.
    The offscreen screen (800px) is narrower than the window, so the real
    horizontal placement degenerates to the screen edge; present the
    panel flush right with the production ``PANEL_GAP`` instead.
    """
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QColor, QPainter, QPixmap

    window_img, popup_img = window.grab(), popup.grab()
    y = popup.frameGeometry().top() - window.frameGeometry().top()
    top_pad = max(0, -y)  # the clamp lets the panel peek 8px above the frame
    x = window_img.width() + PANEL_GAP
    canvas = QPixmap(x + popup_img.width(), top_pad + max(window_img.height(), y + popup_img.height()))
    canvas.fill(QColor("#101216"))
    painter = QPainter(canvas)
    painter.drawPixmap(QPoint(0, top_pad), window_img)
    painter.drawPixmap(QPoint(x, top_pad + y), popup_img)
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
    workdir = Path(tempfile.mkdtemp(prefix="steadycolor-capture-"))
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
        "DJI_20260919174941_0007_D.MP4": FakeClip(
            "DJI_20260919174941_0007_D.MP4", str(_dji_keys_mp4(workdir / "dji.mp4"))
        ),
        "P1020239.MP4": FakeClip("P1020239.MP4", str(_gh7_p2_mp4(workdir / "gh7.mp4"))),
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

        # select the DJI row → the inspector shows WB / lens from the container
        window._table.selectRow(3)
        for _ in range(3):
            app.processEvents()
        inspector = window._inspector
        assert inspector is not None
        out = ROOT / "docs" / "mockups" / f"app_v0_1_inspector{suffix}.png"
        _compose(window, inspector, out)
        window.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
