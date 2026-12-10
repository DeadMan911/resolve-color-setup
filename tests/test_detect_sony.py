"""Detector registry + Sony NRT scanner tests (synthetic containers)."""

from __future__ import annotations

import struct
from pathlib import Path

from steadycolor.detect import Detection, detect, registry
from steadycolor.detect.sony import SonyNrtDetector

_XML = (
    b'<?xml version="1.0"?><NonRealTimeMeta><AcquisitionRecord>'
    b'<Group name="CameraUnitMetadataSet">'
    b'<Item name="CaptureGammaEquation" value="s-log3-cine"/>'
    b'<Item name="CaptureColorPrimaries" value="s-gamut3-cine"/>'
    b"</Group></AcquisitionRecord></NonRealTimeMeta>"
)


def _box(btype: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload) + 8) + btype + payload


def _hdlr() -> bytes:
    return _box(b"hdlr", b"\x00" * 8 + b"nrtm" + b"\x00" * 12 + b"Non-Real Time Metadata")


def test_sony_registered() -> None:
    assert any(isinstance(d, SonyNrtDetector) for d in registry())


def test_detect_meta_container(tmp_path: Path) -> None:
    meta_payload = b"\x00\x00\x00\x00" + _hdlr() + _box(b"xml ", _XML)
    data = _box(b"ftyp", b"mp42" + b"\x00" * 4) + _box(b"mdat", b"\x00" * 64) + _box(b"meta", meta_payload)
    path = tmp_path / "clip.mp4"
    path.write_bytes(data)
    det = detect(path)
    assert det == Detection("Sony", "s-log3-cine", "s-gamut3-cine", "nrt")


def test_detect_nrtm_box(tmp_path: Path) -> None:
    path = tmp_path / "clip2.mp4"
    path.write_bytes(_box(b"ftyp", b"mp42") + _box(b"nrtm", _XML))
    assert detect(path).gamma == "s-log3-cine"


def test_detect_empty_for_plain_file(tmp_path: Path) -> None:
    path = tmp_path / "plain.mp4"
    path.write_bytes(_box(b"ftyp", b"mp42") + _box(b"mdat", b"\x01" * 32))
    assert detect(path).detected is False


def test_detect_missing_file(tmp_path: Path) -> None:
    assert detect(tmp_path / "nope.mp4").detected is False
