import os
import struct
import sys
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

# Qt tests run without a display (PySide6 offscreen platform).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

_XML = (
    b'<?xml version="1.0"?><NonRealTimeMeta><AcquisitionRecord>'
    b'<Group name="CameraUnitMetadataSet">'
    b'<Item name="CaptureGammaEquation" value="s-log3-cine"/>'
    b'<Item name="CaptureColorPrimaries" value="s-gamut3-cine"/>'
    b"</Group></AcquisitionRecord></NonRealTimeMeta>"
)


def _box(btype: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload) + 8) + btype + payload


@pytest.fixture
def make_sony_mp4(tmp_path: Path):
    """Factory: writes a synthetic Sony XAVC-S container with NRT XML."""

    def _make(name: str = "a.mp4") -> Path:
        meta_payload = b"\x00\x00\x00\x00" + _box(b"hdlr", b"\x00" * 20) + _box(b"xml ", _XML)
        data = _box(b"ftyp", b"mp42") + _box(b"mdat", b"\x00" * 16) + _box(b"meta", meta_payload)
        path = tmp_path / name
        path.write_bytes(data)
        return path

    return _make


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    """Shared offscreen QApplication for all GUI tests (was in test_gui_window)."""
    return QApplication.instance() or QApplication([])
